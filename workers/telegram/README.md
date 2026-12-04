# Michkatt Telegram video delivery (grammY + Cloudflare Workers)

This Worker is retained only to deliver an already-rendered MP4 to Telegram. It does not accept production briefs, download ZIP packages, render, edit, generate narration, or search for assets.

## Deploy

1. Deploy this folder as a Cloudflare Worker with Wrangler or the GitHub Actions deployment workflow.
2. Keep the existing `workers.dev` URL and webhook configuration.
3. Set these encrypted Worker secrets:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_WEBHOOK_SECRET`
   - `SETUP_SECRET`
   - `GITHUB_TOKEN` (fine-grained token with Actions: read/write)
   - `ALLOWED_TELEGRAM_USER_ID` (your Telegram numeric user ID)
4. Keep the variables `WORKER_URL`, `GITHUB_REPOSITORY=a2023a10a7-dotcom/YouTube-`, and `PRODUCTION_BRANCH=main`.
5. Set the Telegram webhook once at `https://YOUR-WORKER-URL/setup/YOUR-SETUP-SECRET`.

## Send an existing MP4

Host the video at a direct public HTTPS URL ending in `.mp4`, no larger than 50 MB. In the private bot chat, send:

`/sendvideo https://example.com/finished-video.mp4`

The Worker dispatches `.github/workflows/telegram-send-video.yml`. GitHub Actions downloads that existing MP4 and sends it to the requesting Telegram chat.

## Commands

- `/start`, `/help`: instructions
- `/status`: bot and authorization status
- `/whoami`: Telegram user ID
- `/sendvideo <direct-https-mp4-url>`: deliver an existing video

Never commit bot tokens, webhook secrets, setup secrets, or GitHub tokens to this repository.
