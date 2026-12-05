"""Hybrid documentary media director: Commons photos, illustrative AI images, and sourced charts."""
import argparse, json, os, re, sys, zipfile
from pathlib import Path
from urllib.parse import quote
import math
import requests

MODEL_URL=os.getenv("OLLAMA_CHAT_URL","http://127.0.0.1:11434/api/chat")
MODEL=os.getenv("OLLAMA_MODEL","qwen2.5:7b")
COMMONS_API="https://commons.wikimedia.org/w/api.php"
POLLINATIONS_URL=os.getenv("POLLINATIONS_IMAGE_ENDPOINT","https://image.pollinations.ai/prompt/")
QUICKCHART_URL="https://quickchart.io/chart"
HEADERS={"User-Agent":"MichkattDocumentaryPipeline/1.0 (documentary media research)"}
S=requests.Session()
S.headers.update(HEADERS)

def fallback_director_plan(topic):
    """Safe deterministic fallback with cautious narration and disclosed AI visuals."""
    beats=[
      ("The forces at work",f"To understand {topic}, we must look beyond the headline. The story is shaped by decisions, pressures and systems that interact over time. This opening establishes the central question, identifies the forces involved, and explains why the subject matters."),
      ("How the story began",f"The roots of {topic} lie in developments that built gradually, rather than in one isolated moment. Institutions, people and wider conditions all play a role. The key is to follow the sequence carefully and distinguish documented events from interpretation."),
      ("The human consequences",f"Behind every large system are people making choices and adapting to change. The effects of {topic} can be explored through everyday life, the pressures facing communities, and the different experiences that broad averages can conceal."),
      ("The wider impact",f"The consequences of {topic} do not stop at a single place or institution. Connections between governments, organizations and communities can carry local changes outward. This wider view helps explain why the subject continues to attract attention and debate."),
      ("What happens next",f"The future of {topic} will depend on evidence, decisions and conditions that can still change. There are no simple predictions. What matters is watching the indicators, questioning easy explanations, and understanding the trade-offs behind the choices ahead.")
    ]
    visuals=[
      ["wide cinematic establishing view of the subject","close-up symbolic detail representing the subject","wide conceptual view showing the surrounding system"],
      ["historical atmosphere representing the origins","editorial illustration of key institutions","symbolic visual showing change over time"],
      ["everyday people in a realistic public setting","close-up of hands and ordinary objects","wide view of a community adapting to change"],
      ["connected infrastructure seen from above","documentary view of interconnected systems","wide abstract visualization of global connections"],
      ["dawn skyline suggesting an uncertain future","close-up of a researcher studying evidence","wide cinematic horizon representing choices ahead"]
    ]
    scenes=[]
    for i,(title,narration) in enumerate(beats):
        shots=[]
        for j,description in enumerate(visuals[i]):
            shots.append({"id":f"fallback-{i+1}-{j+1}","visual_type":"ai_scene","visual_query":"",
              "visual_prompt":f"Non-literal editorial documentary illustration about {topic}: {description}. Cinematic photorealistic visual journalism, natural lighting, restrained color palette, 16:9 wide frame, no text, no logos, no recognizable real people, do not depict a specific real event.",
              "shot_type":["establishing","detail","context"][j],
              "camera_movement":["slow push-in","gentle lateral pan","slow pull-back"][j],"transition":"crossfade"})
        scenes.append({"id":f"scene-{i+1}","title":title,"narration":narration,"duration_seconds":20,"subtitle":title,"shots":shots})
    return {"title":topic,"scenes":scenes,"director_mode":"deterministic_fallback",
      "editorial_note":"Fallback script uses cautious general framing; verify topic-specific facts and sources before publication."}

def ask_director(topic):
    """Try compact local inference once; never let model latency block production."""
    prompt=f"""Create a factual English documentary about: {topic}
Return strict JSON with title and exactly 5 scenes, 90-150 seconds total.
Each scene: id,title,narration (35-50 words),duration_seconds (18-25),subtitle (6-12 words),shots (exactly 3).
Each shot: id,visual_type,visual_query (2-4 concrete keywords),visual_prompt,shot_type,camera_movement,transition, optional chart_data.
Use distinct establishing, detail, and context shots. Use real_photo only for identifiable real subjects with precise Commons search terms; use ai_scene for concepts. Never invent chart figures. Only chart with credible named source and exact HTTPS URL. Return JSON only."""
    payload={"model":MODEL,"messages":[
      {"role":"system","content":"You are a factual documentary writer and director. Return valid JSON only."},
      {"role":"user","content":prompt}],"stream":False,"format":"json",
      "options":{"temperature":0.25,"num_predict":2048}}
    try:
        r=S.post(MODEL_URL,json=payload,timeout=(10,180)); r.raise_for_status()
        data=r.json(); content=(data.get("message") or {}).get("content")
        if not isinstance(content,str) or not content.strip(): raise RuntimeError("Ollama returned empty content")
        plan=json.loads(content.strip())
        if not isinstance(plan.get("scenes"),list) or len(plan["scenes"])<4: raise RuntimeError("Incomplete director plan")
        print(f"Director model succeeded: {MODEL}")
        return plan
    except Exception as exc:
        print(f"::warning::Director model unavailable ({type(exc).__name__}: {exc}); using deterministic fallback.")
        return fallback_director_plan(topic)

def commons_asset(query, used_urls=None):
    used_urls=used_urls or set()
    for q in dict.fromkeys([query," ".join(query.split()[:4])]):
        p={"action":"query","format":"json","generator":"search","gsrsearch":f"filetype:bitmap {q}",
           "gsrnamespace":6,"gsrlimit":20,"prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":1920}
        r=S.get(COMMONS_API,params=p,timeout=45); r.raise_for_status()
        ranked=[]
        stop={"the","and","for","with","from","into","over","under","about","photo","image","view"}
        query_terms={t.lower() for t in re.findall(r"[a-z0-9]{3,}",q) if t.lower() not in stop}
        for page in r.json().get("query",{}).get("pages",{}).values():
            info=(page.get("imageinfo") or [{}])[0]; meta=info.get("extmetadata") or {}
            w,h=int(info.get("width",0)),int(info.get("height",0))
            lic=re.sub(r"<[^>]+>","",meta.get("LicenseShortName",{}).get("value","")).strip()
            url=info.get("thumburl") or info.get("url"); pageurl=info.get("descriptionurl")
            # Relevance gate: never choose an unrelated photograph just because it is large.
            title_terms={t.lower() for t in re.findall(r"[a-z0-9]{3,}",page.get("title",""))}
            description=re.sub(r"<[^>]+>"," ",meta.get("ImageDescription",{}).get("value",""))
            description_terms={t.lower() for t in re.findall(r"[a-z0-9]{3,}",description[:3000])}
            matched=query_terms & (title_terms | description_terms)
            overlap=len(matched)
            # Require a meaningful match: one token is not enough for multi-word subjects.
            # Exact subject phrases in Commons titles are accepted as a strong match.
            title_norm=re.sub(r"[^a-z0-9]+"," ",page.get("title","").lower())
            query_norm=" ".join(q.lower().split())
            exact_phrase=bool(query_norm and query_norm in title_norm)
            min_matches=1 if len(query_terms)<=1 or exact_phrase else 2
            if (overlap>=min_matches and w>=1280 and h>0 and w/h>1.35 and url and pageurl and lic
                and url not in used_urls and info.get("mime","").startswith("image/")):
                # Subject match dominates resolution; resolution only breaks relevance ties.
                score=(overlap*1000000000) + (500000000 if exact_phrase else 0) + min(w*h,100000000)
                ranked.append((score,page,info,lic,url,pageurl,meta))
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

def make_asset(scene,i,out,used_urls=None):
    used_urls=used_urls if used_urls is not None else set()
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
        asset=commons_asset(query,used_urls); asset["id"]=sid; used_urls.add(asset["url"]); scene["visual_type"]="real_photo"; return asset
    except Exception as e:
        print(f"Scene {i}: Commons lookup failed ({e}); trying disclosed non-literal AI illustration.")
        path=out/"assets"/f"scene-{i:03d}.png"; path.parent.mkdir(parents=True,exist_ok=True)
        prompt="Non-literal editorial documentary illustration about "+query+". No recognizable real people, no logos, no claim to depict an actual event. Cinematic 16:9 wide composition."
        generate_ai(prompt,path)
        scene["visual_type"]="ai_scene"; scene["visual_disclosure"]="AI-generated non-literal illustration; not a real archival image"
        return {"id":sid,"local_path":f"assets/{path.name}","source":"Pollinations AI image generation fallback",
          "license":"Provider terms apply; verify usage rights before commercial publication","source_url":"https://pollinations.ai/"}

def expand_into_shots(scenes):
    """Keep narration at paragraph level; shots are visual-only children."""
    result=[]
    for si,scene in enumerate(scenes,1):
        raw=scene.get("shots") or []
        if len(raw)<3: raise SystemExit(f"Scene {si}: director must provide at least 3 visual shots")
        narration=str(scene.get("narration","")).strip()
        if len(narration.split())<12: raise SystemExit(f"Scene {si}: narration is too short")
        shots=[]
        for j,shot in enumerate(raw,1):
            if not isinstance(shot,dict): raise SystemExit(f"Scene {si} shot {j} must be an object")
            kind=shot.get("visual_type","real_photo")
            if kind not in ("real_photo","ai_scene","data_chart"): kind="real_photo"
            query=" ".join(str(shot.get("visual_query") or "").split()[:4]).strip()
            if kind=="real_photo" and len(query.split())<2: raise SystemExit(f"Scene {si} shot {j}: real-photo query needs 2-4 concrete keywords")
            shots.append({"id":f"{scene.get('id',si)}-{j}","visual_type":kind,"visual_query":query,
                "visual_prompt":shot.get("visual_prompt") or "","shot_type":shot.get("shot_type","cinematic documentary shot"),
                "camera_movement":shot.get("camera_movement","slow push-in"),"transition":shot.get("transition","crossfade"),
                "chart_data":shot.get("chart_data") or (scene.get("chart_data") if kind=="data_chart" else None)})
        result.append({"id":str(scene.get("id") or si),"title":str(scene.get("title") or ""),
            "narration":narration,"duration_seconds":max(8,min(float(scene.get("duration_seconds",20)),35)),
            "subtitle":str(scene.get("subtitle") or narration),"shots":shots})
    return result

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--topic",required=True); ap.add_argument("--output",default="generated-package"); a=ap.parse_args()
    plan=ask_director(a.topic); scenes=expand_into_shots(plan["scenes"]); plan["scenes"]=scenes
    if len(scenes)<4: raise SystemExit("Director must return at least 4 paragraph scenes.")
    durations=[float(s.get("duration_seconds",20)) for s in scenes]; total=sum(durations)
    if not 90<=total<=180:
        target=max(90,min(175,20*len(scenes))); each=max(12,min(30,round(target/len(scenes))))
        for scene in scenes: scene["duration_seconds"]=each
        total=sum(float(s["duration_seconds"]) for s in scenes)
        print(f"Normalized paragraph durations to {total:.1f}s total.")
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True); assets=[]; used_urls=set(); mix={"real_photo":0,"ai_scene":0,"data_chart":0}; shot_index=0
    for si,scene in enumerate(scenes,1):
        for shot in scene["shots"]:
            shot_index+=1; asset=make_asset(shot,shot_index,out,used_urls); shot["asset_id"]=asset["id"]
            mix[shot["visual_type"]]+=1; assets.append(asset)
            print(f"Scene {si} / shot {shot_index}: {shot['visual_type']} | {asset.get('title',shot.get('visual_query','visual'))}")
    (out/"director_blueprint.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"asset_manifest.json").write_text(json.dumps({"assets":assets},ensure_ascii=False,indent=2),encoding="utf-8")
    with zipfile.ZipFile("documentary-package.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.write(out/"director_blueprint.json","director_blueprint.json"); z.write(out/"asset_manifest.json","asset_manifest.json")
        if (out/"assets").exists():
            for asset_path in sorted((out/"assets").glob("*")): z.write(asset_path,f"assets/{asset_path.name}")
    print(f"Created documentary-package.zip: {shot_index} visual shots in {len(scenes)} narrated paragraphs; media mix={mix}")

if __name__=="__main__": main()
