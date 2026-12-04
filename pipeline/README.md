# Documentary pipeline

Modular workflow inspired by capabilities (not copied source code) from ShortGPT, NarratoAI and MoneyPrinterTurbo.

1. `director.py`: normalizes scene order, narration, shot type, camera movement and transitions from `director_blueprint.json`.
2. `media_matcher.py`: maps scene asset IDs/manifest entries and requires provenance or license metadata.
3. `audio_subtitles.py`: generates Edge-TTS narration and an SRT subtitle track.
4. `prepare.py`: downloads validated HTTPS assets and writes Remotion's `documentary-engine/public/production.json`.

Remotion remains the renderer; FFmpeg/ffprobe validate the final H.264 MP4. No source code from the named projects is copied. This is a capability integration and must not be described as full upstream-project integration.

ZIP contract: include `director_blueprint.json` with `scenes` or `director_decisions`, and `asset_manifest.json` with `assets`. Every asset needs a direct HTTPS URL and a `license`, `license_url`, or `source` provenance field. The pipeline does not fabricate footage or claim a license that is not documented.
