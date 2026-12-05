"""Generate one continuous narration clip per paragraph and subtitle cues."""
import os, subprocess
from pathlib import Path

def media_duration(path: Path) -> float:
    result=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],capture_output=True,text=True,check=True)
    value=float(result.stdout.strip())
    if value<=0: raise RuntimeError(f"Invalid narration duration: {path}")
    return value

def make_audio_and_srt(scenes, public_dir: Path, voice: str | None = None):
    audio_dir=public_dir/"audio"; audio_dir.mkdir(parents=True,exist_ok=True)
    voice=voice or os.getenv("TTS_VOICE","en-US-GuyNeural"); enabled=os.getenv("GENERATE_VOICE","true").lower()=="true"
    elapsed=0.0; srt=[]
    def stamp(sec):
        ms=round(sec*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); sec,ms=divmod(ms,1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"
    for i,scene in enumerate(scenes):
        narration=scene.get("narration",""); duration=float(scene.get("duration_seconds",18))
        if narration and enabled:
            rel=f"audio/paragraph-{i+1:03d}.mp3"; target=public_dir/rel
            subprocess.run(["edge-tts","--voice",voice,"--rate",os.getenv("TTS_RATE","-3%"),"--text",narration,"--write-media",str(target)],check=True)
            scene["voice_file"]=rel; speech=media_duration(target); duration=max(duration,speech+0.35)
        scene["duration_seconds"]=round(duration,3)
        start=elapsed; elapsed+=duration
        text=scene.get("subtitle") or narration
        if text: srt.extend([str(i+1),f"{stamp(start)} --> {stamp(elapsed)}",text,""])
        shots=scene.get("shots") or []
        if shots:
            each=duration/len(shots)
            for shot in shots: shot["duration_seconds"]=round(each,3)
    (public_dir/"subtitles.srt").write_text("\n".join(srt),encoding="utf-8")
