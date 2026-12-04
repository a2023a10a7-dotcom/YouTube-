"""Hybrid documentary media director: Commons photos, illustrative AI images, and sourced charts."""
import argparse, json, os, re, sys, zipfile
from pathlib import Path
from urllib.parse import quote
import math
import requests

MODEL_URL=os.getenv("GH_MODELS_ENDPOINT","https://models.github.ai/inference/chat/completions")
MODEL=os.getenv("GH_MODELS_MODEL","openai/gpt-4o")
COMMONS_API="https://commons.wikimedia.org/w/api.php"
POLLINATIONS_URL=os.getenv("POLLINATIONS_IMAGE_ENDPOINT","https://image.pollinations.ai/prompt/")
QUICKCHART_URL="https://quickchart.io/chart"
HEADERS={"User-Agent":"MichkattDocumentaryPipeline/1.0 (documentary media research)"}
S=requests.Session()
S.headers.update(HEADERS)

def ask_director(topic, token):
    prompt=f"""Create a factual English documentary about: {topic}
Return strict JSON with title and scenes. Create 6-7 scenes, 90-180 seconds total.
Each scene: id,title,narration (35-55 words),duration_seconds (18-25),subtitle,
visual_query,visual_type,visual_prompt,shot_type,camera_movement,transition.
visual_type is real_photo, ai_scene, or data_chart.
Use real_photo for actual people, places, institutions, maps and documented history.
Use ai_scene only for conceptual/symbolic imagery; never impersonate a real person or event.
Use data_chart only for specific figures with chart_data containing chart_type (bar/line/doughnut),
title, labels (2-8), values (same count), dataset_label, data_source_name, data_source_url.
Never invent figures. If reliable sourced figures are unavailable, do not make a chart.
For ai_scene, visual_prompt must be a detailed cinematic 16:9 English prompt, no text/logos,
no recognizable real person. For real_photo, visual_query must be a specific Commons search.
Use rigorous explanatory visual journalism and cautious wording for disputed claims."""
    payload={"model":MODEL,"messages":[
      {"role":"system","content":"Factual documentary writer/director. Return strict JSON only."},
      {"role":"user","content":prompt}],
      "temperature":0.35}
    last_error=None
    for attempt in range(3):
        try:
            r=S.post(MODEL_URL,headers={"Authorization":f"Bearer {token}",
              "Content-Type":"application/json","Accept":"application/json"},
              json=payload,timeout=150)
            if r.status_code in (429,500,502,503,504):
                last_error=f"HTTP {r.status_code}: {r.text[:500]}"
                if attempt<2:
                    import time; time.sleep(2**attempt); continue
                raise RuntimeError(f"GitHub Models temporarily unavailable: {last_error}")
            if not r.ok:
                raise RuntimeError(f"GitHub Models HTTP {r.status_code}; content-type={r.headers.get('content-type','unknown')}; response={r.text[:700]!r}")
            body=r.text.strip()
            if not body:
                last_error=f"empty HTTP {r.status_code} response; content-type={r.headers.get('content-type','unknown')}"
                if attempt<2:
                    import time; time.sleep(2**attempt); continue
                raise RuntimeError(f"GitHub Models returned an empty response after 3 attempts ({last_error})")
            try:
                data=r.json()
            except ValueError:
                last_error=f"non-JSON HTTP {r.status_code}; content-type={r.headers.get('content-type','unknown')}; response={body[:700]!r}"
                if attempt<2:
                    import time; time.sleep(2**attempt); continue
                raise RuntimeError(f"GitHub Models returned invalid JSON after 3 attempts: {last_error}")
            choices=data.get("choices") or []
            if not choices or not isinstance(choices[0],dict):
                raise RuntimeError(f"GitHub Models response has no choices; response={str(data)[:700]}")
            message=choices[0].get("message") or {}
            content=message.get("content")
            if isinstance(content,list):
                content="".join(part.get("text","") for part in content if isinstance(part,dict))
            if not isinstance(content,str) or not content.strip():
                raise RuntimeError(f"GitHub Models returned empty message content; response={str(data)[:700]}")
            raw=content.strip()
            raw=re.sub(r"^```(?:json)?\s*|```$","",raw,flags=re.I).strip()
            try:
                plan=json.loads(raw)
            except ValueError as exc:
                raise RuntimeError(f"GitHub Models message was not strict JSON: {raw[:700]!r}") from exc
            if not isinstance(plan.get("scenes"),list) or not plan["scenes"]:
                raise RuntimeError("GitHub Models returned no documentary scenes")
            return plan
        except requests.RequestException as exc:
            last_error=f"{type(exc).__name__}: {exc}"
            if attempt<2:
                import time; time.sleep(2**attempt); continue
            raise RuntimeError(f"GitHub Models request failed after 3 attempts: {last_error}") from exc
    raise RuntimeError(f"GitHub Models failed: {last_error}")

def commons_asset(query):
    for q in dict.fromkeys([query," ".join(query.split()[:4])]):
        p={"action":"query","format":"json","generator":"search","gsrsearch":f"filetype:bitmap {q}",
           "gsrnamespace":6,"gsrlimit":20,"prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":1920}
        r=S.get(COMMONS_API,params=p,timeout=45); r.raise_for_status()
        ranked=[]
        for page in r.json().get("query",{}).get("pages",{}).values():
            info=(page.get("imageinfo") or [{}])[0]; meta=info.get("extmetadata") or {}
            w,h=int(info.get("width",0)),int(info.get("height",0))
            lic=re.sub(r"<[^>]+>","",meta.get("LicenseShortName",{}).get("value","")).strip()
            url=info.get("thumburl") or info.get("url"); pageurl=info.get("descriptionurl")
            if w>=1280 and h>0 and w/h>1.35 and url and pageurl and lic:
                ranked.append((w*h,page,info,lic,url,pageurl,meta))
        if ranked:
            _,page,info,lic,url,pageurl,meta=max(ranked,key=lambda x:x[0])
            return {"url":url,"license":lic,"license_url":meta.get("LicenseUrl",{}).get("value") or pageurl,
              "source":"Wikimedia Commons","source_url":pageurl,"title":page.get("title",""),
              "width":info.get("width"),"height":info.get("height"),"media_kind":"real_photo"}
    raise RuntimeError(f"No suitably licensed Commons image for {query}")

def chart_data(scene):
    d=scene.get("chart_data") or {}
    labels,values=d.get("labels"),d.get("values")
    if not isinstance(labels,list) or not isinstance(values,list) or not 2<=len(labels)<=8 or len(labels)!=len(values): return None
    try: vals=[float(x) for x in values]
    except (TypeError,ValueError): return None
    if not all(math.isfinite(x) for x in vals): return None
    if not str(d.get("data_source_url","")).startswith("https://") or not d.get("data_source_name"): return None
    kind=d.get("chart_type","bar")
    if kind not in ("bar","line","doughnut"): kind="bar"
    return {**d,"labels":[str(x)[:45] for x in labels],"values":vals,"chart_type":kind}

def render_chart(d,path):
    chart={"type":d["chart_type"],"data":{"labels":d["labels"],"datasets":[{"label":str(d.get("dataset_label") or "Reported value"),
      "data":d["values"],"backgroundColor":["#315b78","#c28c4b","#54806b","#8c6b91","#b45d50","#6b8299","#9a9a62","#64748b"],
      "borderColor":"#d9e2ec","borderWidth":2}]},"options":{"responsive":False,"animation":False,
      "plugins":{"title":{"display":True,"text":str(d.get("title") or "Data comparison"),"color":"#f4f6f8","font":{"size":28}},
      "legend":{"labels":{"color":"#e8edf2"}}},"scales":{"x":{"ticks":{"color":"#e8edf2"},"grid":{"color":"rgba(255,255,255,.12)"}},
      "y":{"beginAtZero":True,"ticks":{"color":"#e8edf2"},"grid":{"color":"rgba(255,255,255,.12)"}}}}}
    if d["chart_type"]=="doughnut": chart["options"].pop("scales",None)
    r=S.post(QUICKCHART_URL,json={"width":1920,"height":1080,"devicePixelRatio":1,"format":"png",
      "backgroundColor":"#101820","version":"4","chart":chart},timeout=90)
    r.raise_for_status()
    if not r.headers.get("content-type","").startswith("image/"): raise RuntimeError("QuickChart returned non-image data")
    path.write_bytes(r.content)
    if path.stat().st_size<1024: raise RuntimeError("QuickChart returned an empty image")

def generate_ai(prompt,path):
    if not prompt or len(prompt.strip())<20: raise ValueError("AI scene needs a detailed visual_prompt")
    url=POLLINATIONS_URL.rstrip("/")+"/"+quote(prompt.strip(),safe="")
    last=None
    for _ in range(2):
        try:
            r=S.get(url,params={"width":1920,"height":1080,"nologo":"true","safe":"true"},timeout=210)
            r.raise_for_status()
            if not r.headers.get("content-type","").lower().startswith("image/"): raise RuntimeError("Pollinations did not return an image")
            path.write_bytes(r.content)
            if path.stat().st_size<1024: raise RuntimeError("Pollinations returned an empty image")
            return
        except Exception as e: last=e
    raise RuntimeError(f"Pollinations legacy no-key endpoint unavailable or rejected request: {last}")

def make_asset(scene,i,out):
    kind=scene.get("visual_type","real_photo")
    sid=str(scene.get("id") or i)
    if kind=="data_chart":
        d=chart_data(scene)
        if d:
            path=out/"assets"/f"scene-{i:03d}.png"; path.parent.mkdir(parents=True,exist_ok=True); render_chart(d,path)
            scene["visual_type"]="data_chart"; scene["chart_source"]={"name":d["data_source_name"],"url":d["data_source_url"]}
            return {"id":sid,"local_path":f"assets/{path.name}","source":"QuickChart rendered chart",
              "license":"Generated visualization; underlying data attribution required","source_url":d["data_source_url"],"media_kind":"data_chart"}
        print(f"Scene {i}: invalid/missing sourced chart data; using AI illustration.")
        kind="ai_scene"
    if kind=="ai_scene":
        path=out/"assets"/f"scene-{i:03d}.png"; path.parent.mkdir(parents=True,exist_ok=True)
        generate_ai(scene.get("visual_prompt") or scene.get("visual_query") or scene.get("title"),path)
        scene["visual_type"]="ai_scene"; scene["visual_disclosure"]="AI-generated illustration; not archival footage"
        return {"id":sid,"local_path":f"assets/{path.name}","source":"Pollinations AI image generation",
          "license":"Provider terms apply; verify usage rights before commercial publication",
          "source_url":"https://pollinations.ai/","media_kind":"ai_scene"}
    query=scene.get("visual_query") or scene.get("title") or "documentary subject"
    try:
        asset=commons_asset(query); asset["id"]=sid; scene["visual_type"]="real_photo"; return asset
    except Exception as e:
        print(f"Scene {i}: Commons lookup failed ({e}); trying disclosed non-literal AI illustration.")
        path=out/"assets"/f"scene-{i:03d}.png"; path.parent.mkdir(parents=True,exist_ok=True)
        prompt="Non-literal editorial documentary illustration about "+query+". No recognizable real people, no logos, no claim to depict an actual event. Cinematic 16:9 wide composition."
        generate_ai(prompt,path)
        scene["visual_type"]="ai_scene"; scene["visual_disclosure"]="AI-generated non-literal illustration; not a real archival image"
        return {"id":sid,"local_path":f"assets/{path.name}","source":"Pollinations AI image generation fallback",
          "license":"Provider terms apply; verify usage rights before commercial publication","source_url":"https://pollinations.ai/"}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--topic",required=True); ap.add_argument("--output",default="generated-package"); a=ap.parse_args()
    token=os.getenv("GH_MODELS_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not token: sys.exit("Missing GitHub Actions GITHUB_TOKEN; workflow requires models: read.")
    plan=ask_director(a.topic,token); scenes=plan["scenes"]
    if len(scenes)<4: raise SystemExit("Director must return at least 4 scenes.")
    total=sum(float(s.get("duration_seconds",0)) for s in scenes)
    if not 90<=total<=180: raise SystemExit(f"Documentary duration {total:.1f}s is outside 90-180s.")
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True); assets=[]; mix={"real_photo":0,"ai_scene":0,"data_chart":0}
    for i,scene in enumerate(scenes,1):
        asset=make_asset(scene,i,out); scene["asset_id"]=asset["id"]
        scene["visual_query"]=scene.get("visual_query") or scene.get("title") or a.topic
        mix[scene["visual_type"]]+=1; assets.append(asset)
        print(f"Scene {i}: {scene['visual_type']} | {asset.get('title',scene.get('title','visual'))}")
    (out/"director_blueprint.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"asset_manifest.json").write_text(json.dumps({"assets":assets},ensure_ascii=False,indent=2),encoding="utf-8")
    with zipfile.ZipFile("documentary-package.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.write(out/"director_blueprint.json","director_blueprint.json"); z.write(out/"asset_manifest.json","asset_manifest.json")
        if (out/"assets").exists():
            for p in sorted((out/"assets").glob("*")): z.write(p,f"assets/{p.name}")
    print(f"Created documentary-package.zip: {len(assets)} scenes; media mix={mix}")

if __name__=="__main__": main()
