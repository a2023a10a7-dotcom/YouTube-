"""Prepare validated paragraph scenes and their independent visual shots."""
import json, sys, zipfile, shutil
from pathlib import Path
from urllib.parse import urlparse
import requests
from director import load_plan
from media_matcher import match_assets
from audio_subtitles import make_audio_and_srt
ROOT=Path(__file__).resolve().parents[1]
ENGINE=ROOT/"documentary-engine"; PUBLIC=ENGINE/"public"; WORK=ROOT/"pipeline-work"
PUBLIC.mkdir(parents=True,exist_ok=True); WORK.mkdir(parents=True,exist_ok=True)
archive=Path(sys.argv[1])
with zipfile.ZipFile(archive) as z:
    for info in z.infolist():
        target=(WORK/info.filename).resolve()
        if not str(target).startswith(str(WORK.resolve())+str(Path("/"))): raise SystemExit("Unsafe ZIP path detected")
        if not info.is_dir():
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as src, open(target,"wb") as dst: shutil.copyfileobj(src,dst,1024*1024)
blue,scenes=load_plan(WORK)
manifest_files=list(WORK.rglob("asset_manifest.json"))
if not manifest_files: raise SystemExit("ZIP must include asset_manifest.json")
manifest=json.loads(manifest_files[0].read_text(encoding="utf-8"))
flat=[]
for scene in scenes:
    for shot in scene["shots"]:
        item=dict(shot); item["asset_id"]=shot.get("asset_id") or shot.get("media_id")
        flat.append(item)
matches=match_assets(flat,manifest)
media_dir=PUBLIC/"media"; media_dir.mkdir(parents=True,exist_ok=True)
# Download each unique source only once. A single asset may be used by
# several shots; re-fetching it for every shot can trigger Wikimedia HTTP 429.
import time
download_cache={}
k=0
for scene in scenes:
    for shot in scene["shots"]:
        source,asset=matches[k]; k+=1
        cache_key=str(asset.get("id") or source)
        if cache_key in download_cache:
            dest,ext=download_cache[cache_key]
        elif asset.get("local_path") and source==asset["local_path"]:
            candidate=(WORK/source).resolve()
            if not str(candidate).startswith(str(WORK.resolve())+str(Path("/"))) or not candidate.is_file(): raise SystemExit(f"Shot {k}: local_path must reference a file inside ZIP")
            ext=candidate.suffix.lower(); dest=media_dir/f"asset-{len(download_cache)+1:03d}{ext}"; shutil.copyfile(candidate,dest)
            download_cache[cache_key]=(dest,ext)
        else:
            headers={"User-Agent":"Michkatt-Documentary-Pipeline/1.0 (documentary media downloader)"}
            response=None
            for attempt in range(6):
                response=requests.get(source,stream=True,timeout=90,headers=headers)
                if response.status_code not in (429,500,502,503,504):
                    break
                retry_after=response.headers.get("Retry-After")
                try: wait=max(2,min(90,int(retry_after))) if retry_after else min(90,5*(2**attempt))
                except ValueError: wait=min(90,5*(2**attempt))
                status=response.status_code
                response.close()
                if attempt==5: raise SystemExit(f"Shot {k}: media host kept returning HTTP {status} after 6 attempts")
                print(f"Shot {k}: HTTP {status}; retrying in {wait}s (attempt {attempt+1}/6)")
                time.sleep(wait)
            try:
                response.raise_for_status()
                final_url=urlparse(response.url)
                if final_url.scheme!="https": raise SystemExit(f"Shot {k}: redirected away from HTTPS")
                ctype=response.headers.get("content-type","").split(";",1)[0].strip().lower()
                if not (ctype.startswith("image/") or ctype.startswith("video/")):
                    raise SystemExit(f"Shot {k}: URL did not return an image/video file (content-type={ctype or 'missing'})")
                ext=Path(urlparse(response.url).path).suffix.lower()
                mime_ext={"image/jpeg":".jpg","image/png":".png","image/webp":".webp","image/gif":".gif","video/mp4":".mp4","video/webm":".webm","video/quicktime":".mov"}
                if ext not in (".mp4",".mov",".webm",".jpg",".jpeg",".png",".webp",".gif"):
                    ext=mime_ext.get(ctype,".mp4" if ctype.startswith("video/") else ".jpg")
                length=int(response.headers.get("content-length") or 0)
                if length>50*1024*1024: raise SystemExit(f"Shot {k}: media exceeds 50 MiB")
                dest=media_dir/f"asset-{len(download_cache)+1:03d}{ext}"; total=0
                with open(dest,"wb") as f_out:
                    for chunk in response.iter_content(1024*1024):
                        if chunk:
                            total+=len(chunk)
                            if total>50*1024*1024: raise SystemExit(f"Shot {k}: media exceeds 50 MiB")
                            f_out.write(chunk)
                if total==0: raise SystemExit(f"Shot {k}: downloaded file is empty")
                download_cache[cache_key]=(dest,ext)
            finally:
                response.close()
        if not dest.is_file() or dest.stat().st_size<128: raise SystemExit(f"Shot {k}: media file is empty/too small")
        shot["media_file"]=f"media/{dest.name}"; shot["media_type"]="image" if ext in (".jpg",".jpeg",".png",".webp") else "video"
make_audio_and_srt(scenes,PUBLIC,voice=blue.get('voice'))
music_url=blue.get("music_url") or manifest.get("music_url"); music_file=None
if music_url:
    u=urlparse(music_url)
    if u.scheme!="https" or not u.netloc or not (blue.get("music_license") or manifest.get("music_license") or manifest.get("music_source")): raise SystemExit("Background music requires an HTTPS URL and license/source metadata")
    r=requests.get(music_url,timeout=90); r.raise_for_status(); (PUBLIC/"audio").mkdir(exist_ok=True); (PUBLIC/"audio/music.mp3").write_bytes(r.content); music_file="audio/music.mp3"
payload={"scenes":scenes,"music_file":music_file,"fps":30}
(PUBLIC/"production.json").write_text(json.dumps(payload,ensure_ascii=False),encoding="utf-8")
print(f"Prepared {len(scenes)} narrated paragraphs and {sum(len(s['shots']) for s in scenes)} visual shots.")
