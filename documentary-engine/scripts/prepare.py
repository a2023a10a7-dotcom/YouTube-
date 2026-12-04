import json, os, re, subprocess, sys, urllib.parse, zipfile
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[1]
WORK=Path("work"); PUBLIC=ROOT/"public"; ASSETS=PUBLIC/"media"; AUDIO=PUBLIC/"audio"
for p in (WORK,PUBLIC,ASSETS,AUDIO): p.mkdir(parents=True,exist_ok=True)
archive=Path(sys.argv[1])
with zipfile.ZipFile(archive) as z:
    names=z.namelist()
    for required in ("director_blueprint.json","asset_manifest.json"):
        if not any(Path(n).name==required for n in names): raise SystemExit(f"ZIP missing required file: {required}")
    z.extractall(WORK)
def locate(name):
    found=list(WORK.rglob(name))
    if not found: raise SystemExit(f"Missing {name}")
    return found[0]
blue=json.loads(locate("director_blueprint.json").read_text(encoding="utf-8"))
manifest=json.loads(locate("asset_manifest.json").read_text(encoding="utf-8"))
scenes=blue.get("scenes") or blue.get("director_decisions") or []
assets=manifest.get("assets") or manifest.get("scenes") or []
if not scenes: raise SystemExit("director_blueprint.json has no scenes array")
def clean(s): return re.sub(r"[^a-zA-Z0-9_-]+","-",str(s))[:70] or "asset"
def fetch(url,dest):
    u=urllib.parse.urlparse(url)
    if u.scheme!="https": raise SystemExit(f"Only HTTPS media URLs are accepted: {url}")
    with requests.get(url,stream=True,timeout=90,headers={"User-Agent":"Michkatt-Documentary-Engine/1.0"}) as r:
        r.raise_for_status()
        with open(dest,"wb") as f:
            for chunk in r.iter_content(1024*1024):
                if chunk: f.write(chunk)
    if not dest.exists() or dest.stat().st_size<1024: raise SystemExit(f"Downloaded media is empty: {url}")
def asset_for(scene,index):
    candidate=scene.get("visual_url") or scene.get("asset_url") or scene.get("media_url")
    if not candidate and index<len(assets):
        a=assets[index]; candidate=a.get("url") or a.get("download_url") or a.get("media_url")
    if not candidate: raise SystemExit(f"Scene {index+1} has no media URL in blueprint/manifest")
    return candidate
prepared=[]; voice_enabled=os.getenv("GENERATE_VOICE","true").lower()=="true"
for i,scene in enumerate(scenes):
    url=asset_for(scene,i); ext=Path(urllib.parse.urlparse(url).path).suffix.lower()
    if ext not in (".mp4",".mov",".webm",".jpg",".jpeg",".png",".webp"): ext=".mp4"
    media_type="image" if ext in (".jpg",".jpeg",".png",".webp") else "video"
    media_name=f"scene-{i+1:03d}{ext}"; fetch(url,ASSETS/media_name)
    narration=str(scene.get("narration") or scene.get("voiceover") or scene.get("text") or "").strip()
    duration=float(scene.get("duration_seconds") or scene.get("duration") or max(5,len(narration.split())/2.5))
    item={"title":scene.get("title") or scene.get("name") or "", "narration":narration,"duration_seconds":max(3,min(duration,90)),"media_file":f"media/{media_name}","media_type":media_type,"subtitle":scene.get("subtitle") or narration}
    if narration and voice_enabled:
        voice=f"audio/voice-{i+1:03d}.mp3"
        subprocess.run(["edge-tts","--voice",os.getenv("TTS_VOICE","en-US-GuyNeural"),"--text",narration,"--write-media",str(PUBLIC/voice)],check=True)
        item["voice_file"]=voice
    prepared.append(item)
music_url=blue.get("music_url") or manifest.get("music_url")
music_file=None
if music_url:
    fetch(music_url,AUDIO/"music.mp3"); music_file="audio/music.mp3"
payload={"scenes":prepared,"music_file":music_file,"fps":30}
(PUBLIC/"production.json").write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8")
print(f"Prepared {len(prepared)} scenes; voiceover={'on' if voice_enabled else 'off'}.")