"""MoneyPrinterTurbo-inspired narration and subtitle generation using Edge-TTS."""
import os, subprocess
from pathlib import Path

def make_audio_and_srt(scenes, public_dir: Path):
    audio_dir=public_dir/"audio"; audio_dir.mkdir(parents=True,exist_ok=True)
    voice=os.getenv("TTS_VOICE","en-US-GuyNeural")
    enabled=os.getenv("GENERATE_VOICE","true").lower()=="true"
    elapsed=0.0; srt=[]
    for i,scene in enumerate(scenes):
        narration=scene["narration"]
        if narration and enabled:
            rel=f"audio/voice-{i+1:03d}.mp3"
            subprocess.run(["edge-tts","--voice",voice,"--rate",os.getenv("TTS_RATE","+0%"),"--text",narration,"--write-media",str(public_dir/rel)],check=True)
            scene["voice_file"]=rel
        start=elapsed; end=elapsed+scene["duration_seconds"]; elapsed=end
        text=scene.get("subtitle") or narration
        if text:
            def stamp(sec):
                ms=round(sec*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
                return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
            srt.extend([str(i+1),f"{stamp(start)} --> {stamp(end)}",text,""])
    (public_dir/"subtitles.srt").write_text("\n".join(srt),encoding="utf-8")
