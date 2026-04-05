# Vikunja2Discord

A service that forwards Vikunja webhook notifications to Discord. It sends task creation, updates, deletions, and other events as intuitive color-coded Discord Embeds.

## Features

- ✅ Supports all Vikunja webhook events
- 🎨 Intuitive color coding by event type (create=green, update=blue, delete=red, etc.)
- 🔗 Specify Discord Webhook ID/Token via URL path (supports multiple channels)
- 🔒 HMAC signature verification support (optional)
- 🐳 Easy deployment with Docker
- 💚 Health check endpoint included

## Supported Events

### Project Events

| Event | Description | Color |
|---------|------|-----|
| `task.created` | Task created | 🟢 Green |
| `task.updated` | Task updated | 🔵 Blue |
| `task.deleted` | Task deleted | 🔴 Red |
| `task.assignee.created` | Assignee added | 🟦 Teal |
| `task.assignee.deleted` | Assignee removed | 🟧 Orange |
| `task.comment.created` | Comment added | 🟣 Purple |
| `task.comment.edited` | Comment edited | 🟪 Deep Purple |
| `task.comment.deleted` | Comment deleted | 🔴 Dark Red |
| `task.attachment.created` | Attachment added | 🔷 Cyan |
| `task.attachment.deleted` | Attachment deleted | 🟠 Deep Orange |
| `task.relation.created` | Task relation created | 🟢 Light Green |
| `task.relation.deleted` | Task relation deleted | 🟡 Amber |
| `project.updated` | Project updated | 🔵 Light Blue |
| `project.deleted` | Project deleted | 🔴 Dark Red |
| `project.shared.user` | Shared with user | 🟦 Teal |
| `project.shared.team` | Shared with team | 🟦 Dark Teal |

### User Events

| Event | Description | Color |
|---------|------|-----|
| `task.reminder.fired` | Reminder | 🟡 Yellow |
| `task.overdue` | Task overdue | 🟠 Orange |
| `tasks.overdue` | Multiple tasks overdue | 🟠 Deep Orange |

## Quick Start

### 1. Get Discord Webhook URL

1. Open the Discord channel where you want to receive notifications
2. Channel Settings → Integrations → Create Webhook
3. Copy the Webhook URL
   - Example: `https://discord.com/api/webhooks/1234567890/AbCdEfGhIjKlMnOpQrStUvWxYz`

### 2. Start with Docker Compose

```bash
docker compose up -d
```

Or build and run the Docker image:

```bash
# Build the image
docker build -t vikunja2discord .

# Run the container
docker run -d \
  --name vikunja2discord \
  -p 5000:5000 \
  vikunja2discord
```

### 3. Configure Webhook in Vikunja

1. Open your Vikunja project settings
2. Webhooks → Create a new Webhook
3. Configure the following:
   - **Target URL**: `http://your-server:5000/webhook/{WEBHOOK_ID}/{WEBHOOK_TOKEN}`
     - If your Discord Webhook URL is `https://discord.com/api/webhooks/1234567890/AbCdEfGhIjKlMnOpQrStUvWxYz`
     - → Use `http://your-server:5000/webhook/1234567890/AbCdEfGhIjKlMnOpQrStUvWxYz`
   - **Events**: Select the events you want to be notified about
   - **Secret**: Set this if you want to use signature verification (optional)

**URL Example:**
```
https://your-domain.com:5000/webhook/1234567890/AbCdEfGhIjKlMnOpQrStUvWxYz
```

## Endpoints

- `POST /webhook/<webhook_id>/<webhook_token>` - Specify Discord Webhook via URL path
- `GET /health` - Health check endpoint

## Environment Variables

| Variable | Required | Default | Description |
|--------|------|-----------|------|
| `VIKUNJA_SECRET` | ❌ | - | Secret for Vikunja Webhook signature verification |
| `PORT` | ❌ | `5000` | Server port number |

## Development

### Run Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Start the application
python app.py
```

### Testing

```bash
# Health check
curl http://localhost:5000/health

# Test webhook (sample payload)
curl -X POST http://localhost:5000/webhook/YOUR_WEBHOOK_ID/YOUR_WEBHOOK_TOKEN \
  -H "Content-Type: application/json" \
  -d '{
    "event_name": "task.created",
    "time": "2024-01-01T12:00:00Z",
    "data": {
      "task": {
        "title": "Test Task",
        "description": "This is a test"
      },
      "project": {
        "title": "Test Project"
      },
      "doer": {
        "username": "testuser"
      }
    }
  }'
```

## Troubleshooting

### Notifications not arriving in Discord

1. Verify the Webhook URL is correct (Discord Webhook ID and Token)
2. Check container logs: `docker compose logs -f`
3. Verify health check is successful: `curl http://localhost:5000/health`
4. Ensure Vikunja can access this service

### Signature verification errors

1. Verify the same `VIKUNJA_SECRET` is set in both Vikunja and Vikunja2Discord
2. If Secret is set in Vikunja, it must also be set in the environment variables

## License

MIT

## References

- [Vikunja Webhooks Documentation](https://vikunja.io/help/webhooks/)
- [Discord Webhooks Guide](https://discord.com/developers/docs/resources/webhook)

