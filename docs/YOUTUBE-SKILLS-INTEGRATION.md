# YouTube Agent Skill integration

The repository contains the original 11 project-local YouTube skills under `.agents/skills/`. This integration makes them a documented specialist layer in the documentary agent rather than pretending they are a video renderer.

## Skill routing

| Skill | Production hand-off |
|---|---|
| `yt-script` | Hook options and narration beat review; preserve the approved documentary facts and screenplay |
| `yt-package` | Final YouTube title + thumbnail-text pairing and lint report |
| `yt-edit` | Timestamped edit decision list from an SRT/VTT/Whisper transcript; approved decisions may be translated into Remotion scene timing |
| `yt-shorts` | Ranked 20–55 second vertical cut candidates, new hooks, on-screen text and crop notes |
| `yt-seo` | Description, restrained tags and three target search queries |
| `yt-chapters` | Validated chapter timestamps from the final timed transcript |
| `yt-plan` | Weekly/monthly publishing plan when requested |
| `yt-comment` | Comment triage and draft replies from comments supplied by the user |
| `yt-viral` | Competitor outlier analysis from a supplied/authorized public-video dataset |
| `yt-retention` | Retention diagnosis from a real YouTube Studio CSV export |
| `yt-audit` | Evidence-based channel audit from actual channel data |

## How the production agent uses them

1. The agent reads `AGENTS.md` and the relevant `SKILL.md` before applying a skill.
2. Existing ZIP package files are ingested as-is and validated. Their approved research, screenplay, director blueprint and asset manifest are not regenerated.
3. The selected skills produce text/JSON deliverables and validation reports.
4. Director-approved scene decisions are passed to the existing Remotion project. FFmpeg/Remotion render the video.
5. The render must pass the existing project/video QA before it can be called complete or delivered.

## Important boundaries

- The 11 skills are not 11 autonomous video renderers. Most are prompt/workflow instructions; six include standard-library Python helpers.
- `yt-edit` creates an edit decision list. It does not cut the media file. Actual cuts and transitions must be implemented in the Remotion timeline.
- `yt-shorts` identifies candidate segments and writes new hooks. A real vertical MP4 still has to be rendered and checked.
- `yt-viral` analyzes a supplied dataset; it does not collect competitor metrics itself. `yt-retention` requires an actual retention export.
- No YouTube publishing, private account access, or automatic comment posting is enabled.
- ZIP intake, validation, local skill execution and rendering must not call OpenAI or another paid LLM API. Use supplied package contents and deterministic local tools.

## Local helper commands

Run each helper from its own directory, for example:

```bash
python3 .agents/skills/yt-script/hookscore.py --hook "Your documentary opening"
python3 .agents/skills/yt-package/title.py --title "Documentary title" --thumb "THUMB TEXT"
python3 .agents/skills/yt-edit/deadair.py transcript.srt --json
python3 .agents/skills/yt-chapters/chapters.py transcript.srt --target 8 --json
python3 .agents/skills/yt-retention/retention.py retention.csv --json
python3 .agents/skills/yt-viral/swipe.py collected.json --min 2.0 --json
```

The helper commands require Python 3 and local input files; they do not need API keys.
