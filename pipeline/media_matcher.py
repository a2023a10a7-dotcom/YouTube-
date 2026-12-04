"""NarratoAI-inspired deterministic asset-to-scene matching and provenance checks."""
from urllib.parse import urlparse

def match_assets(scenes, manifest):
    assets=manifest.get("assets") or manifest.get("scenes") or []
    if not isinstance(assets,list): raise SystemExit("asset_manifest.json assets must be an array")
    used=set(); result=[]
    for i,scene in enumerate(scenes):
        chosen=None
        if scene.get("asset_id") is not None:
            chosen=next((a for a in assets if str(a.get("id") or a.get("asset_id"))==str(scene["asset_id"])),None)
        if chosen is None and i<len(assets) and i not in used: chosen=assets[i]; used.add(i)
        url=scene.get("visual_url") or (chosen or {}).get("url") or (chosen or {}).get("download_url") or (chosen or {}).get("media_url")
        if not url: raise SystemExit(f"Scene {i+1} has no matched media URL; provide visual_url or a corresponding manifest asset")
        u=urlparse(url)
        if u.scheme!="https" or not u.netloc: raise SystemExit(f"Scene {i+1}: media URL must be HTTPS")
        license_info=(chosen or {}).get("license") or (chosen or {}).get("license_url") or (chosen or {}).get("source")
        if not license_info:
            raise SystemExit(f"Scene {i+1}: asset provenance/license is missing; add license, license_url, or source in asset_manifest.json")
        result.append((url,chosen or {}))
    return result
