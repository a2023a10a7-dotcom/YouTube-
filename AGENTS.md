# Agent operating instructions

This repository is a documentary production system. Use the project-local YouTube skills in `.agents/skills/` as specialist capabilities; do not treat them as a replacement for the renderer.

## Production order

1. Read the supplied project brief, research analysis, screenplay, director blueprint, and asset manifest. Treat supplied ZIP contents as the source of truth; do not restart topic research or rewrite approved materials unless the user explicitly asks.
2. For a new script request, apply `yt-script` to improve the opening hook and beat structure. Preserve verified facts and the requested documentary voice.
3. Apply `yt-package` to create and lint the title/thumbnail-text pairing.
4. Apply `yt-edit` to a timestamped transcript when one exists. Its output is an edit decision list only; it does not edit media. Translate approved cuts into the Remotion timeline only when timing and footage support them.
5. Use `yt-chapters` after the final narration/transcript is timed. Validate chapter rules before adding them to YouTube metadata.
6. Use `yt-seo` for the final description, limited relevant tags, and target queries.
7. Use `yt-shorts` after the long-form timeline is approved. Produce candidate vertical cut plans; do not claim a Short has been rendered until Remotion/FFmpeg creates and verifies the file.
8. Use `yt-plan` only for channel scheduling requests.
9. Use `yt-viral` only when the user supplies or authorizes collection of public competitor-video data. Do not invent view counts or claim this tool fetches YouTube data.
10. Use `yt-retention` only with a real YouTube Studio retention export; use `yt-audit` only with actual channel/video evidence; use `yt-comment` only with supplied comments.

## Execution rules

- The six Python helpers are local, dependency-free analysis tools. Run them with Python 3 from their own skill directories; preserve JSON output when a downstream step needs machine-readable data.
- These skills do not publish to YouTube, access private channel data, generate footage, synthesize narration, or render MP4 files.
- The `yt-edit` output is not a media edit. Remotion and FFmpeg remain the only video execution path.
- Keep the production hand-off explicit: approved title/thumbnail brief, script, timed transcript/edit decisions, chapter block, SEO metadata, Shorts cut plans, director blueprint, asset provenance, and final MP4.
- Never mark a render successful merely because a blueprint or artifact exists. Require the rendered MP4 and the repository's QA checks.
- Do not call OpenAI or any paid LLM API as part of ZIP intake, validation, skill routing, or rendering. Use the files supplied by the user and deterministic local tools. If a requested task truly requires unavailable external research or generation, report the limitation rather than silently invoking an API.
- Do not publish or upload automatically. Return the generated artifact for user review.
