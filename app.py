#!/usr/bin/env python3
"""
Vikunja to Discord Webhook Bridge
Receives webhooks from Vikunja and forwards them to Discord as embeds
"""

import os
import json
import hmac
import hashlib
import re
from datetime import datetime
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

VIKUNJA_SECRET = os.environ.get('VIKUNJA_SECRET', '')

# Color mapping for different event types (Discord embed colors in decimal)
EVENT_COLORS = {
    # Task events
    'task.created': 0x43A047,      # Green - creation
    'task.updated': 0x1E88E5,      # Blue - update
    'task.deleted': 0xE53935,      # Red - deletion

    # Task assignee events
    'task.assignee.created': 0x00897B,  # Teal - assigned
    'task.assignee.deleted': 0xFF6F00,  # Orange - unassigned

    # Task comment events
    'task.comment.created': 0x8E24AA,   # Purple - new comment
    'task.comment.edited': 0x5E35B1,    # Deep purple - edited comment
    'task.comment.deleted': 0xD32F2F,   # Dark red - deleted comment

    # Task attachment events
    'task.attachment.created': 0x00ACC1,  # Cyan - new attachment
    'task.attachment.deleted': 0xF4511E,  # Deep orange - deleted attachment

    # Task relation events
    'task.relation.created': 0x7CB342,   # Light green - new relation
    'task.relation.deleted': 0xFB8C00,   # Amber - deleted relation

    # Project events
    'project.updated': 0x039BE5,         # Light blue - project update
    'project.deleted': 0xC62828,         # Dark red - project deletion
    'project.shared.user': 0x00897B,     # Teal - shared with user
    'project.shared.team': 0x00796B,     # Dark teal - shared with team

    # User events (reminders and overdue)
    'task.reminder.fired': 0xFDD835,     # Yellow - reminder
    'task.overdue': 0xF57C00,            # Orange - overdue
    'tasks.overdue': 0xEF6C00,           # Dark orange - multiple overdue
}

# Event name translations for better readability
EVENT_NAMES = {
    'task.created': 'Task Created',
    'task.updated': 'Task Updated',
    'task.deleted': 'Task Deleted',
    'task.assignee.created': 'Assignee Added',
    'task.assignee.deleted': 'Assignee Removed',
    'task.comment.created': 'Comment Added',
    'task.comment.edited': 'Comment Edited',
    'task.comment.deleted': 'Comment Deleted',
    'task.attachment.created': 'Attachment Added',
    'task.attachment.deleted': 'Attachment Deleted',
    'task.relation.created': 'Task Relation Created',
    'task.relation.deleted': 'Task Relation Deleted',
    'project.updated': 'Project Updated',
    'project.deleted': 'Project Deleted',
    'project.shared.user': 'Shared with User',
    'project.shared.team': 'Shared with Team',
    'task.reminder.fired': 'Reminder',
    'task.overdue': 'Task Overdue',
    'tasks.overdue': 'Multiple Tasks Overdue',
}


def verify_signature(payload, signature):
    """Verify HMAC signature if secret is configured"""
    if not VIKUNJA_SECRET:
        return True

    expected_signature = hmac.new(
        VIKUNJA_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(signature, expected_signature)


def strip_html(text):
    """Remove HTML tags from text"""
    if not text:
        return text
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Decode HTML entities
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&amp;', '&')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def create_discord_embed(event_name, event_time, data):
    """Create Discord embed from Vikunja webhook data"""
    color = EVENT_COLORS.get(event_name, 0x607D8B)  # Default: Blue Grey
    title = EVENT_NAMES.get(event_name, event_name)

    embed = {
        'title': title,
        'color': color,
        'timestamp': event_time,
        'fields': []
    }

    # Add fields based on event type
    if 'task' in data:
        task = data['task']
        embed['fields'].append({
            'name': 'Task',
            'value': task.get('title', 'N/A'),
            'inline': False
        })

        if task.get('description'):
            # Strip HTML tags from description
            desc = strip_html(task['description'])
            # Limit description length
            if len(desc) > 200:
                desc = desc[:200] + '...'
            if desc:  # Only add if there's content after stripping HTML
                embed['fields'].append({
                    'name': 'Description',
                    'value': desc,
                    'inline': False
                })

        if task.get('done'):
            embed['fields'].append({
                'name': 'Status',
                'value': '✅ Completed',
                'inline': True
            })

        if task.get('due_date'):
            embed['fields'].append({
                'name': 'Due Date',
                'value': task['due_date'][:10],  # YYYY-MM-DD
                'inline': True
            })

    if 'project' in data:
        project = data['project']
        embed['fields'].append({
            'name': 'Project',
            'value': project.get('title', 'N/A'),
            'inline': True
        })

    if 'comment' in data:
        comment = data['comment']
        comment_text = strip_html(comment.get('comment', ''))[:200]
        if len(comment.get('comment', '')) > 200:
            comment_text += '...'
        if comment_text:
            embed['fields'].append({
                'name': 'Comment',
                'value': comment_text,
                'inline': False
            })

    if 'assignee' in data:
        assignee = data['assignee']
        embed['fields'].append({
            'name': 'Assignee',
            'value': assignee.get('username', 'N/A'),
            'inline': True
        })

    if 'doer' in data:
        doer = data['doer']
        embed['footer'] = {
            'text': f"By: {doer.get('username', 'N/A')}"
        }

    return embed


def send_to_discord(embed, discord_webhook_url):
    """Send embed to Discord webhook"""
    if not discord_webhook_url:
        app.logger.error('Discord webhook URL not provided')
        return False

    payload = {
        'embeds': [embed]
    }

    try:
        response = requests.post(
            discord_webhook_url,
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        return True
    except requests.exceptions.RequestException as e:
        app.logger.error(f'Failed to send to Discord: {e}')
        return False


@app.route('/webhook/<webhook_id>/<webhook_token>', methods=['POST'])
def webhook(webhook_id, webhook_token):
    """Handle incoming Vikunja webhooks

    URL pattern:
    - POST /webhook/<id>/<token> - Uses Discord webhook ID and token from URL
    """
    # Verify signature if secret is configured
    if VIKUNJA_SECRET:
        signature = request.headers.get('X-Vikunja-Signature', '')
        if not verify_signature(request.data, signature):
            app.logger.warning('Invalid signature')
            return jsonify({'error': 'Invalid signature'}), 401

    # Build Discord webhook URL from path parameters
    discord_webhook_url = f'https://discord.com/api/webhooks/{webhook_id}/{webhook_token}'
    app.logger.info(f'Using Discord webhook from URL path: {webhook_id}')

    try:
        payload = request.json
        event_name = payload.get('event_name')
        event_time = payload.get('time')
        data = payload.get('data', {})

        app.logger.info(f'Received webhook: {event_name}')

        # Create and send Discord embed
        embed = create_discord_embed(event_name, event_time, data)

        if send_to_discord(embed, discord_webhook_url):
            return jsonify({'status': 'ok'}), 200
        else:
            return jsonify({'error': 'Failed to send to Discord'}), 500

    except Exception as e:
        app.logger.error(f'Error processing webhook: {e}')
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'}), 200


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)

