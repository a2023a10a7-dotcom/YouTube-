import {readFile,writeFile,mkdir,access,copyFile} from "node:fs/promises";
import {resolve,basename,extname} from "node:path";
import {spawn} from "node:child_process";
import {acquirePexelsClip} from "./asset-acquisition.mjs";
import {generateAmbientScore} from "./ambient-score.mjs";

const exists=async p=>{try{await access(p);return true}catch{return false}};
const first=(...xs)=>xs.find(x=>x!==undefined&&x!==null&&x!=="");
const arr=x=>Array.isArray(x)?x:[];
const downloadedUrlCache=new Map();
async function fetchWithRetry(url,options={},attempts=5){
 let last;
 for(let attempt=0;attempt<attempts;attempt++){
  try{
   const response=await fetch(url,{...options,headers:{"User-Agent":"MichkattDocumentaryBot/1.0 (documentary media acquisition; contact: project repository)",...(options.headers??{})}});
   if(response.ok)return response;
   last=new Error("Asset download failed ("+response.status+"): "+url);
   if(response.status!==429&&response.status<500)throw last;
   const retryAfter=Number(response.headers.get("retry-after"));
   const delay=Number.isFinite(retryAfter)&&retryAfter>0?Math.min(retryAfter*1000,60000):15000*Math.pow(2,attempt);
   await new Promise(resolve=>setTimeout(resolve,delay));
  }catch(error){last=error;if(attempt===attempts-1)throw last;}
 }
 throw last??new Error("Asset download failed: "+url);
}
async function localizeAsset(asset,root,index){
 const raw=first(asset.localPath,asset.path,asset.file,asset.filename,asset.src,asset.url,asset.downloadUrl,asset.download_url);
 if(!raw)return null;
 if(/^https?:\/\//i.test(String(raw))){
  const cached=downloadedUrlCache.get(String(raw));
  if(cached)return cached;
  const res=await fetchWithRetry(raw);
  const ext=extname(new URL(raw).pathname)||".mp4";
  const name="asset-"+index+ext;const path=resolve("public/assets",name);
  await mkdir("public/assets",{recursive:true});await writeFile(path,Buffer.from(await res.arrayBuffer()));
  const localized={path,publicPath:"/assets/"+name};downloadedUrlCache.set(String(raw),localized);
  return localized;
 }
 const candidates=[resolve(root,String(raw)),resolve(root,basename(String(raw))),resolve(String(raw))];
 for(const p of candidates)if(await exists(p)){
  await mkdir("public/assets",{recursive:true});
  const name="zip-"+index+extname(p);const target=resolve("public/assets",name);
  if(p!==target)await copyFile(p,target);
  return {path:target,publicPath:"/assets/"+name};
 }
 return null;
}
function cuesFromNarration(text,duration){
 const clean=String(text||"").trim();if(!clean)return [];
 const parts=clean.match(/[^.!?]+[.!?]?/g)||[clean];
 const total=parts.reduce((n,s)=>n+s.trim().length,0)||1;let cursor=0;
 return parts.map(part=>{const start=duration*cursor/total;cursor+=part.trim().length;return {startSeconds:start,endSeconds:duration*cursor/total,text:part.trim()};}).filter(x=>x.text);
}
async function voice(text,id){
 const path=resolve("public/assets","narration-"+id+".wav");
 const child=spawn("espeak-ng",["-v","en-us","-s","155","-w",path,String(text)],{stdio:"inherit"});
 const code=await new Promise((ok,fail)=>{child.on("error",fail);child.on("close",ok)});
 if(code!==0||!(await exists(path)))throw new Error("Local espeak-ng narration failed for scene "+id);
 return {path,publicPath:"/assets/"+basename(path)};
}

async function acquireCommons(query,index,preferVideo=true){
 const search=async q=>{
  const params=new URLSearchParams({action:"query",generator:"search",gsrnamespace:"6",gsrlimit:"20",gsrsearch:q,prop:"imageinfo",iiprop:"url|extmetadata",format:"json",origin:"*"});
  const response=await fetch("https://commons.wikimedia.org/w/api.php?"+params.toString(),{headers:{"User-Agent":"MichkattDocumentaryBot/1.0 (documentary media acquisition)"}});
  if(!response.ok)throw new Error("Wikimedia Commons search failed: HTTP "+response.status);
  const data=await response.json();
  return Object.values(data.query?.pages??[]).map(page=>({page,info:page.imageinfo?.[0],meta:page.imageinfo?.[0]?.extmetadata??{}})).filter(x=>x.info?.url);
 };
 const licenseName=x=>String(x.meta.LicenseShortName?.value??"").replace(/<[^>]+>/g,"").replace(/\s+International$/i,"").trim();
 const approved=x=>/^(CC0|Public domain|PD|CC BY(?:-SA)?(?: 1\.[0-9]| 2\.[0-9]| 3\.[0-9]| 4\.[0-9])?)$/i.test(licenseName(x));
 // Search the director's exact phrase first, then progressively simpler subject phrases.
 const clean=query.replace(/\b(archival|archive|footage|video|cinematic|wide|1970s|1970|first|early|modern|full length)\b/gi," ").replace(/\s+/g," ").trim();
 const queries=[...new Set([query,clean,clean.split(" ").filter(w=>w.length>3).slice(-3).join(" "), "Airbus aircraft airport"].filter(Boolean))];
 let selected=null;
 for(const q of queries){
  let results=await search((preferVideo?"filetype:video ":"")+q);
  selected=results.find(x=>approved(x)&&String(x.info.mime??"").startsWith("video/"));
  if(!selected){
   results=await search(q);
   selected=results.find(x=>approved(x)&&String(x.info.mime??"").startsWith("image/"));
  }
  if(selected)break;
 } if(!selected)return null;
 const ext=extname(new URL(selected.info.url).pathname)|| (String(selected.info.mime).startsWith("video/")?".webm":".jpg");
 const name="commons-"+index+ext;
 const path=resolve("public/assets",name);
 const download=await fetchWithRetry(selected.info.url);
 await mkdir("public/assets",{recursive:true});
 await writeFile(path,Buffer.from(await download.arrayBuffer()));
 const license=licenseName(selected)||"License not identified";
 const artist=String(selected.meta.Artist?.value??"").replace(/<[^>]+>/g,"").trim();
 return {path,publicPath:"/assets/"+name,asset:{assetId:"commons-"+index,source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/"+encodeURIComponent(selected.page.title.replace(/ /g,"_")),creator:artist,licenseReference:license+" — "+String(selected.meta.LicenseUrl?.value??"https://commons.wikimedia.org/wiki/Commons:Licensing"),localPath:path,publicPath:"/assets/"+name,mimeType:selected.info.mime}};
}

const curatedVisuals={
 "01":{url:"https://upload.wikimedia.org/wikipedia/commons/6/65/05.02.72_Airbus_roule_pour_la_1%C3%A8re_fois_%281972%29_-_53Fi1938.jpg",source:"Wikimedia Commons — Toulouse Municipal Archives",sourceUrl:"https://commons.wikimedia.org/wiki/File:05.02.72_Airbus_roule_pour_la_1%C3%A8re_fois_(1972)_-_53Fi1938.jpg",creator:"André Cros / Archives municipales de Toulouse",licenseReference:"CC BY-SA 4.0"},
 "02":{url:"https://upload.wikimedia.org/wikipedia/commons/6/65/05.02.72_Airbus_roule_pour_la_1%C3%A8re_fois_%281972%29_-_53Fi1938.jpg",source:"Wikimedia Commons — Toulouse Municipal Archives",sourceUrl:"https://commons.wikimedia.org/wiki/File:05.02.72_Airbus_roule_pour_la_1%C3%A8re_fois_(1972)_-_53Fi1938.jpg",creator:"André Cros / Archives municipales de Toulouse",licenseReference:"CC BY-SA 4.0"},
 "03":{url:"https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4a/28.10.72_1er_Vol_d%27Airbus_%281972%29_-_53Fi1979_%28cropped%2C_restored%29.jpg/960px-28.10.72_1er_Vol_d%27Airbus_%281972%29_-_53Fi1979_%28cropped%2C_restored%29.jpg",source:"Wikimedia Commons — Toulouse Municipal Archives",sourceUrl:"https://commons.wikimedia.org/wiki/File:28.10.72_1er_Vol_d%27Airbus_(1972)_-_53Fi1979.jpg",creator:"André Cros / Archives municipales de Toulouse; restored by Kashmiri",licenseReference:"CC BY-SA 4.0"},
 "04":{url:"https://upload.wikimedia.org/wikipedia/commons/6/65/05.02.72_Airbus_roule_pour_la_1%C3%A8re_fois_%281972%29_-_53Fi1938.jpg",source:"Wikimedia Commons — Toulouse Municipal Archives",sourceUrl:"https://commons.wikimedia.org/wiki/File:05.02.72_Airbus_roule_pour_la_1%C3%A8re_fois_(1972)_-_53Fi1938.jpg",creator:"André Cros / Archives municipales de Toulouse",licenseReference:"CC BY-SA 4.0"},
 "05":{url:"https://upload.wikimedia.org/wikipedia/commons/b/b1/EasyJet_airbus_A320_cockpit.jpg",source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/File:EasyJet_airbus_A320_cockpit.jpg",creator:"Exilexi",licenseReference:"CC BY 4.0"},
 "06":{url:"https://upload.wikimedia.org/wikipedia/commons/b/b1/EasyJet_airbus_A320_cockpit.jpg",source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/File:EasyJet_airbus_A320_cockpit.jpg",creator:"Exilexi",licenseReference:"CC BY 4.0"},
 "07":{url:"https://thumb.wikimedia.org/wikipedia/commons/thumb/0/05/Airbus_A320_family.JPG/1280px-Airbus_A320_family.JPG",source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/File:Airbus_A320_family.JPG",creator:"MJQH",licenseReference:"See Commons file page for current license"},
 "08":{url:"https://upload.wikimedia.org/wikipedia/commons/d/de/Airbus_A380.jpg",source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/File:Airbus_A380.jpg",creator:"Dmitry A. Mottl",licenseReference:"Public domain"},
 "09":{url:"https://upload.wikimedia.org/wikipedia/commons/f/f1/Airbus_Helicopters_H145.jpg",source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/File:Airbus_Helicopters_H145.jpg",creator:"Alexandre Prevot",licenseReference:"CC BY-SA 2.0"},
 "10":{url:"https://upload.wikimedia.org/wikipedia/commons/3/30/A321_final_assembly_%289351765668%29.jpg",source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/File:A321_final_assembly_(9351765668).jpg",creator:"DearEdward",licenseReference:"CC BY 2.0"},
 "11":{url:"https://upload.wikimedia.org/wikipedia/commons/4/4c/ZEROeLogo.png",source:"Wikimedia Commons — Airbus ZEROe logo",sourceUrl:"https://commons.wikimedia.org/wiki/File:ZEROeLogo.png",creator:"Airbus",licenseReference:"CC BY-SA 4.0"},
 "12":{url:"https://upload.wikimedia.org/wikipedia/commons/a/a0/D-AIXI_at_MUC.jpg",source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/File:D-AIXI_at_MUC.jpg",creator:"Juke Schweizer",licenseReference:"CC BY-SA 4.0"}
};

const root="extracted";
const director=JSON.parse(await readFile(resolve(root,"director_blueprint.json"),"utf8"));
const manifest=JSON.parse(await readFile(resolve(root,"asset_manifest.json"),"utf8"));
const scenes=arr(director.scenes??director.blueprint?.scenes);
if(!scenes.length)throw new Error("director_blueprint.json has no scenes[] array; cannot safely infer a timeline.");
const listed=arr(manifest.assets??manifest.items??manifest.media??manifest.files??manifest);
const assets=[],renderScenes=[];
await mkdir("public/project",{recursive:true});await mkdir("public/assets",{recursive:true});
for(let i=0;i<scenes.length;i++){
 const s=scenes[i],id=String(first(s.id,s.sceneId,"scene-"+(i+1))).replace(/[^a-zA-Z0-9_-]/g,"-");
 const visualQuery=String(first(s.visualQuery,s.visual_query,s.visual?.searchQuery,s.visual?.search_query,s.visual?.query,s.visual?.description,s.visual?.prompt,s.visual?.title,s.visualDescription,s.visual_description,s.title,s.description,"")).trim();
 const duration=Number(first(s.durationSeconds,s.duration_seconds,s.duration,8));
 if(!Number.isFinite(duration)||duration<2||duration>180)throw new Error("Invalid duration for scene "+id);
 const assetRef=first(s.assetId,s.asset_id,s.visual?.assetId,s.visual?.asset_id,s.asset);
 const match=listed.find(a=>String(first(a.assetId,a.id,a.name,a.filename))===String(assetRef)) ??
  listed.find(a=>String(first(a.sceneId,a.scene_id))===id) ?? listed[i];
 const curated=curatedVisuals[id];
 let media=null;
 if(match){try{media=await localizeAsset(match,root,i);}catch(error){console.warn("Manifest asset unavailable for "+id+": "+error.message);}}
 if(!media&&curated){try{media=await localizeAsset({url:curated.url},root,i);}catch(error){console.warn("Curated asset unavailable for "+id+"; trying Commons fallback: "+error.message);}}
 if(!media&&s.visual?.src)media=await localizeAsset({src:s.visual.src},root,i);
 if(!media&&visualQuery){
  const commons=await acquireCommons(visualQuery,i,true);
  if(commons){media={path:commons.path,publicPath:commons.publicPath};assets.push(commons.asset);}
 }
 if(!media&&visualQuery&&process.env.PEXELS_API_KEY){
  const got=await acquirePexelsClip({query:visualQuery,apiKey:process.env.PEXELS_API_KEY,outputDirectory:"public/assets"});
  media={path:got.localPath,publicPath:got.publicPath};assets.push(got);
 }
 if(!media)throw new Error("No suitable licensed video/image was found for scene "+id+". Add a licensed media file/URL to asset_manifest.json or configure PEXELS_API_KEY.");
 const narration=String(first(s.narration,s.voiceover,s.script,s.audio?.narration,"")).trim();
 if(!narration)throw new Error("Scene "+id+" has no narration text; refusing to create a silent placeholder.");
 const spoken=await voice(narration,id);
 const ext=extname(media.path).toLowerCase();
 const kind=[".png",".jpg",".jpeg",".webp"].includes(ext)?"image":"video";
 const visual={kind,src:media.publicPath,title:s.visual?.title??s.title??"",subtitle:s.visual?.subtitle??s.subtitle??"",eyebrow:s.visual?.eyebrow??s.eyebrow??""};
 const audio=[{src:spoken.publicPath,volume:1,fadeInSeconds:.08,fadeOutSeconds:.15}];
 renderScenes.push({id,durationSeconds:duration,visual,motion:s.motion??{enter:"rise-fade",scaleFrom:1.04},transition:s.transition??{kind:"fade",durationFrames:12},style:s.style??{},captions:arr(s.captions).length?s.captions:cuesFromNarration(narration,duration),audio});
 assets.push({assetId:"scene-media-"+id,source:String(first(curated?.source,match?.source,"ZIP asset manifest")),sourceUrl:String(first(curated?.sourceUrl,match?.sourceUrl,match?.url,"user-supplied ZIP asset")),licenseReference:String(first(curated?.licenseReference,match?.licenseReference,match?.license,"User-supplied asset; verify rights before publication")),localPath:media.path,publicPath:media.publicPath});
 assets.push({assetId:"voice-"+id,source:"Local espeak-ng TTS",sourceUrl:"https://github.com/espeak-ng/espeak-ng",licenseReference:"Review installed voice/data licensing before publication",localPath:spoken.path,publicPath:spoken.publicPath});
}
const durationSeconds=renderScenes.reduce((n,s)=>n+s.durationSeconds,0);
const soundtrack=await generateAmbientScore({durationSeconds,outputPath:"public/assets/original-ambient.wav"});
assets.push({assetId:"original-ambient-score",source:"Original procedural audio",sourceUrl:"https://github.com/a2023a10a7-dotcom/YouTube-",licenseReference:"Generated locally by project; review before publication",localPath:soundtrack.path,publicPath:soundtrack.publicPath});
const title=String(first(director.title,director.project?.title,"Documentary"));
const blueprint={title,scenes:renderScenes,assets,soundtrack};
await writeFile("public/project/props.json",JSON.stringify({scenes:renderScenes,soundtrack:{src:soundtrack.publicPath,volume:.22,duckingVolume:.1,fadeInSeconds:4,fadeOutSeconds:5}},null,2)+"\n");
await writeFile("public/project/blueprint.json",JSON.stringify(blueprint,null,2)+"\n");
console.log(JSON.stringify({title,sceneCount:renderScenes.length,assetCount:assets.length,durationSeconds,voice:"local espeak-ng",openAIUsed:false},null,2));
