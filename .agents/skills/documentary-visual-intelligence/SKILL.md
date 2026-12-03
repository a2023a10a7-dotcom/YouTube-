---
name: documentary-visual-intelligence
description: Select, verify, and sequence documentary visuals against narration and the director blueprint. Use during every documentary production before rendering.
---

# Documentary Visual Intelligence

## Purpose

Turn each narration beat into a specific, evidence-aligned visual plan. This skill complements the existing research, AI director, Pexels acquisition, Remotion renderer, and QA pipeline. It does not replace them and must not bypass Telegram or GitHub Actions.

## Required workflow

1. Read the approved research report, narration, and scene blueprint. Treat the research report as the factual source of truth.
2. Split narration into visual beats. Target approximately **5 seconds per shot**; normally use 4–7 seconds. Keep longer shots only when a map, chart, archival document, or continuous action genuinely needs more time.
3. For every beat, identify:
   - the exact narration span and its start/end time;
   - the historical person, place, event, object, process, or concept being described;
   - the visual purpose (evidence, context, geography, scale, comparison, atmosphere, or transition);
   - the required visual type: authentic archival footage/photo, contemporary footage, map, chart, diagram, document, or restrained title card.
4. Write a concrete search query describing what must actually appear in frame. Avoid generic queries such as “history”, “technology”, or “war”.
5. Search eligible providers. Prefer primary-source archives, museums, government collections, universities, Wikimedia Commons, Internet Archive, and reputable stock providers where their terms permit the intended use.
6. Evaluate each candidate for subject match, date/place accuracy, visual clarity, resolution, provenance, license/usage terms, and whether it is actually the depicted event rather than an illustrative substitute.
7. Do not label illustrative stock footage as authentic archival evidence. If no suitable authentic asset is found, mark the beat as an illustration and state that limitation.
8. Avoid repeating the same asset. Reuse is allowed only when the narration intentionally returns to the same subject and the reuse has a clear editorial purpose.
9. Record for every selected asset: scene ID, narration span, query, provider, asset ID, source URL, creator when available, license/usage reference, local path, and a short reason for selection.
10. Pass the selected asset IDs and scene timing to the existing renderer. Never invent file IDs, URLs, licenses, or provenance.

## Editorial rules

- Visuals must follow the narration, not merely match its broad topic.
- Prefer a specific, informative visual over decorative footage.
- Use maps for location, routes, borders, and geographic change; use charts for quantified comparisons; use diagrams for mechanisms and systems.
- Numbers, dates, and named claims shown on screen must match the research report.
- Preserve chronology and geography. Do not use a modern image as if it depicted a historical event.
- Respect provider terms, attribution requirements, privacy, and copyright. A publicly accessible image is not automatically reusable.
- If source evidence is weak, flag the scene for human review rather than silently guessing.

## Output contract

Produce a visual decision list with one record per shot:

```json
{
  "sceneId": "scene-001",
  "startSeconds": 0,
  "durationSeconds": 5,
  "narration": "Exact narration span",
  "visualIntent": "What the viewer should understand",
  "visualType": "archival-photo",
  "searchQuery": "Specific subject, place, date, and framing",
  "assetId": "provider-asset-id",
  "sourceUrl": "https://...",
  "creator": null,
  "licenseReference": "Provider license or rights statement URL",
  "authenticity": "verified-archival",
  "selectionReason": "Why this asset directly supports the narration",
  "reviewRequired": false
}
```

Use `reviewRequired: true` whenever authenticity, rights, identity, date, location, or factual fit is uncertain. Do not render a scene with a missing asset source or missing provenance record.
