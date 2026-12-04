# Michkatt — Telegram video delivery

This repository now contains only Telegram video delivery. It does not research, write scripts, acquire media, generate narration, edit, or render videos.

## Send a finished MP4
1. Host the finished MP4 at a direct, publicly downloadable HTTPS URL ending in `.mp4`.
2. Send the bot: `/sendvideo https://your-host.example/video.mp4`.
3. The bot starts the **Telegram video delivery** GitHub Actions workflow.
4. The workflow downloads the existing MP4 and sends it to this Telegram chat.

The file must be no larger than 50 MB. The URL must permit direct downloading without login or an interstitial page.

## GitHub Actions secrets
- `TELEGRAM_BOT_TOKEN`
- `GITHUB_TOKEN` (Actions: write; Contents: read)
- `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` only for automatic Worker deployment.

## Cloudflare Worker variables/secrets
Keep: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `SETUP_SECRET`, `WORKER_URL`, `GITHUB_TOKEN`, and `GITHUB_REPOSITORY=a2023a10a7-dotcom/YouTube-`.
Optional: `PRODUCTION_BRANCH=main`, `ALLOWED_TELEGRAM_USER_ID=8253589285`.
Default authorized owner ID: `8253589285`.

## Bot commands
- `/start`, `/help`: instructions
- `/status`: connection and authorization status
- `/whoami`: Telegram user ID
- `/sendvideo <direct-https-mp4-url>`: send a finished video

This service transfers an already-created video only. It does not create one.
