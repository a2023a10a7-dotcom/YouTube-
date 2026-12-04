"""Generate a documentary blueprint and licensed Pexels asset manifest from a topic.
Requires GH_MODELS_TOKEN (GitHub Models token with models:read) and PEXELS_API_KEY.
"""
import argparse, json, os, re, sys, zipfile
from pathlib import Path
import requests

MODEL_URL=os.getenv("GH_MODELS_ENDPOINT","https://models.inference.ai.azure.com/chat/completions")
MODEL=os.getenv("GH_MODELS_MODEL","gpt-4o")
PEXELS_URL="https://api.pexels.com/videos/search"
LICENSE_URL="https://www.pexels.com/license/"

def ask_director(topic, token):
    prompt=f"""Create a factual English-language documentary plan about: {topic}
Return ONLY valid JSON, no markdown, with keys title and scenes.
Create 6-8 scenes for a 2-3 minute documentary. Each scene must have:
id, title, narration (natural professional US English, 35-55 words),
duration_seconds (18-25), subtitle (short readable caption),
visual_query (specific searchable real-world footage), shot_type,
camera_movement, transition. Avoid fabricated facts and add no citations.
Style: rigorous explanatory visual journalism, original wording, not imitation of any named creator."""
    r=requests.post(MODEL_URL,headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"},
        json={"model":MODEL,"messages":[{"role":"system","content":"You are a factual documentary writer and film director. Output strict JSON only."},{"role":"user","content":prompt}],"temperature":0.5},
        timeout=120)
    r.raise_for_status()
    content=r.json()["choices"][0]["message"]["content"].strip()
    content=re.sub(r"^\`\`\`(?:json)?|\`\`\`$","",content,flags=re.I).strip()
    data=json.loads(content)
    if not isinstance(data.get("scenes"),list) or not data["scenes"]: raise ValueError("Model returned no scenes")
    return data

def pexels_asset(query, api_key):
    # Retry broader queries if a specific visual search returns no usable clip.
    candidates=[]
    for candidate in (query, " ".join(query.split()[:3]), "documentary " + " ".join(query.split()[:2]), "world economy business finance"):
        candidate=candidate.strip()
        if candidate and candidate.lower() not in [x.lower() for x in candidates]:
            candidates.append(candidate)
    for candidate in candidates:
        r=requests.get(PEXELS_URL,headers={"Authorization":api_key},
            params={"query":candidate,"orientation":"landscape","size":"large","per_page":15},timeout=45)
        r.raise_for_status()
        for v in r.json().get("videos",[]):
            files=sorted(v.get("video_files",[]),key=lambda x:(x.get("width",0),x.get("height",0)),reverse=True)
            for f in files:
                if f.get("link") and f.get("width",0)>=1280 and f.get("height",0)>0 and f["width"]/f["height"]>1.5:
                    return {"id":str(v["id"]),"url":f["link"],"license":"Pexels License","license_url":LICENSE_URL,
                            "source":"Pexels","source_url":v.get("url"),"photographer":v.get("user",{}).get("name",""),
                            "width":f.get("width"),"height":f.get("height"),"search_query":candidate}
    raise RuntimeError(f"No suitable horizontal Pexels clip found after fallback searches for: {query}")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--topic",required=True)
    p.add_argument("--output",default="generated-package")
    a=p.parse_args()
    model_token=os.getenv("GH_MODELS_TOKEN") or os.getenv("GITHUB_MODELS_TOKEN")
    pexels=os.getenv("PEXELS_API_KEY")
    if not model_token: sys.exit("Missing GH_MODELS_TOKEN (GitHub Models token with models:read).")
    if not pexels: sys.exit("Missing PEXELS_API_KEY.")
    plan=ask_director(a.topic,model_token)
    scenes=plan["scenes"]
    if len(scenes)<4: raise SystemExit("Director must return at least 4 scenes.")
    total=sum(float(s.get("duration_seconds",0)) for s in scenes)
    if total>180: raise SystemExit(f"Director plan is {total:.1f}s; maximum is 180s.")
    if total<90: raise SystemExit(f"Director plan is only {total:.1f}s; expected at least 90s.")
    assets=[]
    for i,scene in enumerate(scenes,1):
        asset=pexels_asset(scene.get("visual_query") or scene.get("title") or a.topic,pexels)
        asset["id"]=str(scene.get("id") or i)
        scene["asset_id"]=asset["id"]
        assets.append(asset)
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    (out/"director_blueprint.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"asset_manifest.json").write_text(json.dumps({"assets":assets},ensure_ascii=False,indent=2),encoding="utf-8")
    with zipfile.ZipFile("documentary-package.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.write(out/"director_blueprint.json","director_blueprint.json")
        z.write(out/"asset_manifest.json","asset_manifest.json")
    print(f"Created documentary-package.zip with {len(assets)} licensed-source assets.")

if __name__=="__main__": main()
