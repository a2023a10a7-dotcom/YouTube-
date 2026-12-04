"""ShortGPT-inspired scene planning normalizer; consumes the supplied director blueprint."""
from pathlib import Path
import json

def load_plan(root: Path):
    candidates=list(root.rglob("director_blueprint.json"))
    if not candidates: raise SystemExit("ZIP must include director_blueprint.json")
    data=json.loads(candidates[0].read_text(encoding="utf-8"))
    raw=data.get("scenes") or data.get("director_decisions") or []
    if not isinstance(raw,list) or not raw: raise SystemExit("Blueprint needs a non-empty scenes/director_decisions array")
    scenes=[]
    for i,s in enumerate(raw):
        if not isinstance(s,dict): raise SystemExit(f"Scene {i+1} must be an object")
        narration=str(s.get("narration") or s.get("voiceover") or s.get("voice_over") or s.get("text") or "").strip()
        duration=float(s.get("duration_seconds") or s.get("duration") or max(5,len(narration.split())/2.4))
        scenes.append({
          "id":str(s.get("id") or s.get("scene_id") or i+1),
          "title":str(s.get("title") or s.get("name") or ""),
          "narration":narration,
          "duration_seconds":max(3,min(duration,90)),
          "shot_type":s.get("shot_type") or s.get("shot") or "cinematic establishing shot",\n          "camera_movement":s.get("camera_movement") or s.get("movement") or "slow push-in",\n          "visual_disclosure":s.get("visual_disclosure") or "",
          "camera_movement":s.get("camera_movement") or s.get("movement") or "slow push-in",
          "transition":s.get("transition") or "crossfade",
          "subtitle":str(s.get("subtitle") or narration),
          "asset_id":s.get("asset_id") or s.get("media_id"),
          "visual_url":s.get("visual_url") or s.get("asset_url") or s.get("media_url")
        })
    return data,scenes
