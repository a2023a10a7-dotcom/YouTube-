"""Build a production ZIP from exactly the scene URLs supplied by Telegram."""
import json, os, zipfile
from pathlib import Path
from urllib.parse import urlparse
raw=os.environ.get("SCENE_URLS","")
title=os.environ.get("TOPIC","User-selected documentary scenes").strip() or "User-selected documentary scenes"
try: items=json.loads(raw)
except Exception as exc: raise SystemExit(f"SCENE_URLS must be valid JSON: {exc}")
if not isinstance(items,list) or not 1<=len(items)<=20: raise SystemExit("Supply between 1 and 20 scene URLs")
assets=[]; scenes=[]
for i,item in enumerate(items,1):
    if not isinstance(item,dict): raise SystemExit(f"Scene {i} must be an object")
    url=str(item.get("url","")).strip(); u=urlparse(url)
    if u.scheme!="https" or not u.netloc or u.username or u.password: raise SystemExit(f"Scene {i}: only public HTTPS URLs are allowed")
    label=str(item.get("label") or f"Scene {i}").strip()[:100]; aid=f"user-scene-{i:02d}"
    assets.append({"id":aid,"url":url,"source":"URL explicitly supplied by the Telegram user","license":"User-supplied media; rights not independently verified"})
    scenes.append({"id":f"scene-{i:02d}","title":label,"narration":"","duration_seconds":8,"subtitle":label,
      "shots":[{"id":f"shot-{i:02d}-01","asset_id":aid,"shot_type":"user_selected","camera_movement":"slow push-in","transition":"crossfade","visual_disclosure":"User-provided media"}]})
root=Path("telegram-scene-package"); root.mkdir(exist_ok=True)
(root/"director_blueprint.json").write_text(json.dumps({"title":title,"scenes":scenes},ensure_ascii=False,indent=2),encoding="utf-8")
(root/"asset_manifest.json").write_text(json.dumps({"assets":assets},ensure_ascii=False,indent=2),encoding="utf-8")
with zipfile.ZipFile("documentary-package.zip","w",zipfile.ZIP_DEFLATED) as z:
    z.write(root/"director_blueprint.json","director_blueprint.json")
    z.write(root/"asset_manifest.json","asset_manifest.json")
print(f"Created package for exactly {len(items)} user-supplied media URLs.")
