# Production brief — The Amazon: The Green Lung Under Threat

- Runtime: exactly 300 seconds (6 scenes: 35, 45, 55, 70, 55, 40 seconds).
- Language: English narration and captions.
- Format: 1920x1080, 30 fps, MP4/H.264.
- Editorial tone: cinematic, factual, urgent but not sensational.
- Production route: local ZIP/director blueprint adapter; no OpenAI API calls.
- Visuals: acquire scene-matched stills or video from Wikimedia Commons only when license metadata is compatible with CC0, Public Domain, CC BY, or CC BY-SA. Preserve source, creator, and license in the asset register. Do not use Airbus assets or unrelated fallback footage.
- Voice: local espeak-ng English voice; disclose in production notes that this is synthetic TTS.
- Music: original procedural ambient score generated locally by the project.
- Render: Remotion; run npm test, QA, and ffmpeg decode validation before delivery.
- Delivery: upload verified MP4 as GitHub Actions artifact and send to the configured Telegram chat.
