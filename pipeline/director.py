"""Normalize paragraph-level director plans while preserving nested visual shots."""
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
        shots=s.get("shots") or []
        if not shots and (s.get("asset_id") or s.get("visual_url") or s.get("media_url")):
            shots=[{"id":str(s.get("id") or i+1),"asset_id":s.get("asset_id") or s.get("media_id"),
                    "visual_url":s.get("visual_url") or s.get("asset_url") or s.get("media_url"),
                    "shot_type":s.get("shot_type"),"camera_movement":s.get("camera_movement"),
                    "visual_disclosure":s.get("visual_disclosure"),"transition":s.get("transition")}]
        if not shots: raise SystemExit(f"Scene {i+1} has no visual shots")
        scenes.append({"id":str(s.get("id") or s.get("scene_id") or i+1),
          "title":str(s.get("title") or s.get("name") or ""),"narration":narration,
          "duration_seconds":max(3,min(duration,90)),"subtitle":str(s.get("subtitle") or narration),
          "shots":shots})
    return data,scenes
