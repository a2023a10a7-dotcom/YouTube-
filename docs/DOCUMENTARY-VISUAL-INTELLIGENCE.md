# Documentary Visual Intelligence

The repository now defines a dedicated visual-selection skill at `.agents/skills/documentary-visual-intelligence/SKILL.md`.

It is designed to sit between the research/narration/Director's Blueprint stages and asset acquisition/rendering. Its editorial target is approximately five seconds per shot (normally 4–7 seconds), with an asset-level provenance record and an explicit distinction between verified archival evidence and illustrative footage.

## Existing architecture preserved

- The Remotion documentary renderer and its existing scene, caption, audio, and transition structure remain in place.
- The existing Telegram webhook remains the user-facing intake and dispatch route.
- The existing GitHub Actions workflow remains responsible for production and Telegram ZIP validation.
- Existing YouTube skills under `.agents/skills/yt-*` are retained; this adds a documentary-specific visual skill rather than replacing them.

## Important implementation boundary

This skill is an agent instruction and output contract. The current Pexels adapter still uses metadata/text heuristics, not semantic frame-level verification. Full automatic visual verification, cross-scene duplicate detection, and multi-provider archival search require corresponding runtime adapters and tests before they can be described as implemented.

## Upstream creator-assistance skills

The existing YouTube skills are adapted from [Jakeschincariol/youtube-agent-skill](https://github.com/Jakeschincariol/youtube-agent-skill), MIT-licensed. See [OPEN_SOURCE_YOUTUBE_AGENT_SKILL.md](OPEN_SOURCE_YOUTUBE_AGENT_SKILL.md) for attribution and adaptation boundaries.
