# Michkatt Telegram documentary production

## Full production from one JSON file (recommended)

Send a `.json` document to the bot in a private chat. The file contains the complete director package: title, voiceover script, scene durations, subtitles, per-shot media references, visual direction, asset URLs, and optional licensed background music.

The Worker validates the uploaded JSON envelope and dispatches it to GitHub Actions. The production job validates the full specification, creates the ZIP package, downloads only the referenced assets, generates English narration with Edge-TTS, writes subtitles, renders with Remotion, validates the MP4 (H.264, 1920x1080, <=180 seconds), compresses it, and sends it to Telegram.

### Required JSON shape

- `title`: documentary title
- `language`: informational language label
- `voice`: Edge-TTS voice, e.g. `en-US-ChristopherNeural`
- `assets`: array of unique `{id,url,source,license}` records. URLs must be direct public HTTPS media URLs.
- `scenes`: array of `{id,title,duration_seconds,narration,subtitle,shots}`. Every scene needs narration and at least one shot. Each shot must reference an existing `asset_id`.
- `music` (optional): `{url,source,license}` with a direct HTTPS audio URL.

Limits: 48 KB JSON document; 30 scenes; 60 assets; each downloaded media file <=50 MiB. Scene duration is 3-90 seconds. Final documentary target is <=180 seconds. If the narration takes longer than the planned scene duration, the voiceover duration extends the scene; the final 3-minute validation still applies.

### Example

See `example-production-spec.json`. Replace every placeholder URL with a real direct media-file URL, and replace the license/source placeholders with accurate information. Do not claim a license that has not been checked.

The system uses only the assets referenced by the uploaded specification; it does not search for replacements. A failed URL or missing asset stops production and is reported in the Actions log.

## Simple URL-only mode

```text
/render Documentary title
Opening | https://host.example/image.jpg
Second shot | https://host.example/clip.mp4
```

This mode remains available for quick visual-only tests; it does not include a script, so it does not generate narration.

## Existing MP4

`/sendvideo https://example.com/finished-video.mp4`

## Commands

- `/start`, `/help`
- `/status`, `/whoami`
- Send a complete `.json` production file
- `/render` for simple URL-only input
- `/sendvideo` to deliver an existing MP4

## Deployment

The GitHub Actions Worker deployment workflow publishes changes to `workers/telegram/src/index.js` when Cloudflare secrets are configured. Preserve existing Worker secrets and webhook settings. Never commit secrets.
