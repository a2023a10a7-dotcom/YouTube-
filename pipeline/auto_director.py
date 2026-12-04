"""Generate an English documentary package using GitHub Models and Wikimedia Commons.
No third-party API keys are required when run inside GitHub Actions with models:read.
"""
import argparse
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import requests

MODEL_URL = os.getenv("GH_MODELS_ENDPOINT", "https://models.github.ai/inference/chat/completions")
MODEL = os.getenv("GH_MODELS_MODEL", "openai/gpt-4o")
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "MichkattDocumentaryPipeline/1.0 (documentary media research)"

def ask_director(topic, token):
    prompt = f"""Create a factual English-language documentary plan about: {topic}
Return ONLY valid JSON with keys title and scenes.
Create 6-7 scenes for a 2-3 minute documentary. Each scene must have:
id, title, narration (professional natural US English, 35-55 words),
duration_seconds (18-25), subtitle (short readable caption),
visual_query (searchable subject for historical photographs, maps, institutions,
economic activity, political events, archival documents or landscapes),
shot_type, camera_movement, transition.
Avoid fabricated facts. Use cautious wording for disputed political/economic claims.
Style: rigorous explanatory visual journalism with original wording."""
    response = requests.post(
        MODEL_URL,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "You are a factual documentary writer and film director. Output strict JSON only."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.45,
        },
        timeout=150,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"].strip()
    content = re.sub(r"^\`\`\`(?:json)?\\s*|\`\`\`$", "", content, flags=re.I).strip()
    plan = json.loads(content)
    if not isinstance(plan.get("scenes"), list) or not plan["scenes"]:
        raise ValueError("GitHub Models returned no scenes")
    return plan

def commons_search(query, limit=20):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
        "iiurlwidth": 1920,
    }
    response = requests.get(
        COMMONS_API,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=45,
    )
    response.raise_for_status()
    return response.json().get("query", {}).get("pages", {}).values()

def commons_asset(query):
    # Broaden search terms progressively; use a global map/earth image as final search fallback.
    queries = [
        query,
        " ".join(query.split()[:4]),
        "historical map world economy",
        "world map political",
        "Earth from space",
    ]
    seen = set()
    for candidate in queries:
        candidate = candidate.strip()
        if not candidate or candidate.lower() in seen:
            continue
        seen.add(candidate.lower())
        pages = commons_search(candidate)
        ranked = []
        for page in pages:
            info = (page.get("imageinfo") or [{}])[0]
            width, height = int(info.get("width", 0)), int(info.get("height", 0))
            meta = info.get("extmetadata") or {}
            license_name = re.sub(r"<[^>]+>", "", meta.get("LicenseShortName", {}).get("value", "")).strip()
            license_url = meta.get("LicenseUrl", {}).get("value", "")
            image_url = info.get("thumburl") or info.get("url")
            description_url = info.get("descriptionurl")
            if not image_url or not description_url or not license_name:
                continue
            if width < 1280 or height < 1 or width / height <= 1.35:
                continue
            ranked.append((width * height, page, info, license_name, license_url, image_url, description_url))
        if ranked:
            ranked.sort(key=lambda item: item[0], reverse=True)
            _, page, info, license_name, license_url, image_url, description_url = ranked[0]
            return {
                "id": str(page.get("pageid") or page.get("title")),
                "url": image_url,
                "license": license_name,
                "license_url": license_url or description_url,
                "source": "Wikimedia Commons",
                "source_url": description_url,
                "title": page.get("title", ""),
                "width": info.get("width"),
                "height": info.get("height"),
                "search_query": candidate,
            }
    raise RuntimeError(
        f"Wikimedia Commons returned no suitable freely licensed landscape image after fallback searches for: {query}"
    )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    parser.add_argument("--output", default="generated-package")
    args = parser.parse_args()

    token = os.getenv("GH_MODELS_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not token:
        sys.exit("Missing GitHub Actions GITHUB_TOKEN; workflow requires models: read.")

    plan = ask_director(args.topic, token)
    scenes = plan["scenes"]
    if len(scenes) < 4:
        raise SystemExit("Director must return at least 4 scenes.")
    total = sum(float(scene.get("duration_seconds", 0)) for scene in scenes)
    if total > 180:
        raise SystemExit(f"Director plan is {total:.1f}s; maximum is 180s.")
    if total < 90:
        raise SystemExit(f"Director plan is only {total:.1f}s; expected at least 90s.")

    assets = []
    for index, scene in enumerate(scenes, 1):
        query = scene.get("visual_query") or scene.get("title") or args.topic
        asset = commons_asset(query)
        asset["id"] = str(scene.get("id") or index)
        scene["asset_id"] = asset["id"]
        scene["visual_query"] = query
        assets.append(asset)
        print(f"Scene {index}: Wikimedia Commons match: {asset['title']} ({asset['license']})")

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "director_blueprint.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (output / "asset_manifest.json").write_text(
        json.dumps({"assets": assets}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with zipfile.ZipFile("documentary-package.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(output / "director_blueprint.json", "director_blueprint.json")
        archive.write(output / "asset_manifest.json", "asset_manifest.json")
    print(f"Created documentary-package.zip with {len(assets)} Wikimedia Commons assets.")

if __name__ == "__main__":
    main()
