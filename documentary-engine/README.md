# Michkatt Documentary Engine

Independent production module inside this repository. The existing Telegram delivery Worker and its seven retained files are not modified by this engine.

## Input ZIP contract
The ZIP must contain:
- `director_blueprint.json`: an object with a `scenes` array. Each scene supports `title`, `narration` (or `voiceover` / `text`), `duration_seconds`, and a direct HTTPS `visual_url` (or `asset_url` / `media_url`).
- `asset_manifest.json`: an object with an `assets` array; each asset may provide `url`, `download_url`, or `media_url`. The manifest can supply the media URL when the matching blueprint scene does not.

Supported media: MP4, MOV, WebM, JPG, JPEG, PNG, WebP. Remote media must be directly downloadable over HTTPS. The source ZIP must contain actual media URLs; the engine does not invent footage.

## Render
The GitHub Actions workflow accepts a direct HTTPS ZIP URL and Telegram chat ID, downloads and validates the package, generates English narration with Edge-TTS by default, renders a 1920x1080 H.264 MP4 with Remotion, validates it with ffprobe, uploads an artifact, and sends the finished MP4 to Telegram.

Optional repository variable `TTS_VOICE` can select an Edge-TTS voice (default `en-US-GuyNeural`). Set `GENERATE_VOICE=false` to disable narration. Add repository secret `TELEGRAM_BOT_TOKEN` for Telegram delivery.

Only use media you have permission to download and publish. Keep attribution/license information in the asset manifest.
