# Michkatt Telegram scene intake and video delivery

The Telegram Worker accepts a private production request from the authorized account and dispatches the documentary workflow.

## Render from only the media links you provide

Send one Telegram message in this exact format:

```text
/render Documentary title
Opening shot | https://host.example/direct-image.jpg
Second shot | https://host.example/direct-video.mp4
Third shot | https://host.example/another-direct-image.png
```

- Use one direct HTTPS image/video file URL per line.
- Optional label before a pipe (`|`) becomes that scene's title.
- Maximum 20 links per request; each downloaded asset is limited to 50 MiB.
- The production job downloads only the submitted URLs. It does not run the AI director, search Wikimedia, call Pollinations, or substitute other visuals.
- The remote URL must respond with an `image/*` or `video/*` content type. Ordinary webpage URLs are not direct media links.
- Media rights are not independently verified; submit only assets you have permission to use.
- This URL-only mode makes a visual sequence from your supplied assets. It does not create narration from the links.

## Send an existing MP4

`/sendvideo https://example.com/finished-video.mp4`

This dispatches `.github/workflows/telegram-send-video.yml`.

## Commands

- `/start`, `/help`: instructions
- `/status`: bot and authorization status
- `/whoami`: Telegram user ID
- `/render <title>\n<label> | <direct media URL>...`: render only supplied scene media
- `/sendvideo <direct-https-mp4-url>`: deliver an existing video

## Deploy

The GitHub Actions workflow `.github/workflows/telegram-worker-check.yml` validates and deploys the Worker on push when `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` repository secrets are configured. Preserve the existing Worker secrets and webhook URL. Never commit secrets to this repository.
