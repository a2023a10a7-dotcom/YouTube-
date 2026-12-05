"""Build a complete documentary package from a Telegram-uploaded JSON director file."""
import json, os, zipfile
from pathlib import Path
from urllib.parse import urlparse

raw=os.environ.get("PRODUCTION_SPEC","")
if not raw: raise SystemExit("PRODUCTION_SPEC is empty")
try: data=json.loads(raw)
except Exception as exc: raise SystemExit(f"Production file is not valid JSON: {exc}")
if not isinstance(data,dict): raise SystemExit("Top-level JSON must be an object")
title=str(data.get("title") or data.get("topic") or "").strip()
if not title: raise SystemExit("Missing title/topic")
scenes=data.get("scenes")
assets=data.get("assets")
if not isinstance(scenes,list) or not scenes: raise SystemExit("scenes must be a non-empty array")
if not isinstance(assets,list) or not assets: raise SystemExit("assets must be a non-empty array")
if len(scenes)>30 or len(assets)>60: raise SystemExit("Limit: 30 scenes and 60 assets")
asset_map={}
for i,a in enumerate(assets,1):
    if not isinstance(a,dict): raise SystemExit(f"Asset {i} must be an object")
    aid=str(a.get("id") or "").strip()
    url=str(a.get("url") or "").strip()
    u=urlparse(url)
    if not aid or u.scheme!="https" or not u.netloc or u.username or u.password: raise SystemExit(f"Asset {i}: id and public HTTPS url are required")
    if not (a.get("license") or a.get("license_url") or a.get("source")): raise SystemExit(f"Asset {aid}: include source or license")
    if aid in asset_map: raise SystemExit(f"Duplicate asset id: {aid}")
    asset_map[aid]=a
normalized=[]
for i,s in enumerate(scenes,1):
    if not isinstance(s,dict): raise SystemExit(f"Scene {i} must be an object")
    narration=str(s.get("narration") or s.get("voiceover") or "").strip()
    if not narration: raise SystemExit(f"Scene {i} is missing narration/voiceover text")
    shots=s.get("shots")
    if not isinstance(shots,list) or not shots: raise SystemExit(f"Scene {i} needs at least one shot")
    for j,shot in enumerate(shots,1):
        if not isinstance(shot,dict): raise SystemExit(f"Scene {i}, shot {j} must be an object")
        aid=str(shot.get("asset_id") or "").strip()
        if aid not in asset_map: raise SystemExit(f"Scene {i}, shot {j}: unknown asset_id {aid}")
    duration=float(s.get("duration_seconds") or 0)
    if duration<=0 or duration>90: raise SystemExit(f"Scene {i}: duration_seconds must be between 0 and 90")
    item=dict(s); item["id"]=str(s.get("id") or f"scene-{i:02d}")
    item["title"]=str(s.get("title") or "")
    item["narration"]=narration
    item["subtitle"]=str(s.get("subtitle") or narration)
    item["duration_seconds"]=duration
    normalized.append(item)
music=data.get("music") or {}
blueprint={"title":title,"language":data.get("language","en"),"voice":data.get("voice","en-US-ChristopherNeural"),
           "scenes":normalized}
manifest={"assets":assets}
if isinstance(music,dict) and music.get("url"):
    u=urlparse(str(music["url"]))
    if u.scheme!="https" or not u.netloc: raise SystemExit("music.url must be HTTPS")
    if not (music.get("license") or music.get("source")): raise SystemExit("Music needs license or source metadata")
    manifest["music_url"]=music["url"]; manifest["music_license"]=music.get("license") or music.get("source")
root=Path("telegram-production-package"); root.mkdir(exist_ok=True)
(root/"director_blueprint.json").write_text(json.dumps(blueprint,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"asset_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
with zipfile.ZipFile("documentary-package.zip","w",zipfile.ZIP_DEFLATED) as z:
    z.write(root/"director_blueprint.json","director_blueprint.json")
    z.write(root/"asset_manifest.json","asset_manifest.json")
print(f"Created full production package: {len(normalized)} scenes, {len(assets)} assets.")
