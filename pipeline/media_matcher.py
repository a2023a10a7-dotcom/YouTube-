"""Deterministic asset-to-scene matching with mandatory provenance."""
from urllib.parse import urlparse

def match_assets(scenes, manifest):
    assets=manifest.get("assets") or manifest.get("scenes") or []
    if not isinstance(assets,list): raise SystemExit("asset_manifest.json assets must be an array")
    used=set(); result=[]
    for i,scene in enumerate(scenes):
        chosen=None
        if scene.get("asset_id") is not None:
            chosen=next((a for a in assets if str(a.get("id") or a.get("asset_id"))==str(scene["asset_id"])),None)
        if chosen is None and i<len(assets) and i not in used:
            chosen=assets[i]; used.add(i)
        chosen=chosen or {}
        url=scene.get("visual_url") or chosen.get("url") or chosen.get("download_url") or chosen.get("media_url")
        local_path=chosen.get("local_path")
        if not url and not local_path: raise SystemExit(f"Scene {i+1} has no matched media URL or local_path")
        if url:
            u=urlparse(url)
            if u.scheme!="https" or not u.netloc: raise SystemExit(f"Scene {i+1}: media URL must be HTTPS")
        if not (chosen.get("license") or chosen.get("license_url") or chosen.get("source")):
            raise SystemExit(f"Scene {i+1}: asset provenance/license is missing")
        result.append((url or local_path,chosen))
    return result
