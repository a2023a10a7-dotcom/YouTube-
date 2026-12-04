import {readFile,writeFile,mkdir,access,copyFile} from "node:fs/promises";
import {resolve,basename,extname} from "node:path";
import {spawn} from "node:child_process";
import {acquirePexelsClip} from "./asset-acquisition.mjs";
import {generateAmbientScore} from "./ambient-score.mjs";

const exists=async p=>{try{await access(p);return true}catch{return false}};
const first=(...xs)=>xs.find(x=>x!==undefined&&x!==null&&x!=="");
const arr=x=>Array.isArray(x)?x:[];
const downloadedUrlCache=new Map();
let lastAssetRequestAt=0;
async function fetchWithRetry(url,options={},attempts=5){
 let last;
 for(let attempt=0;attempt<attempts;attempt++){
  // Wikimedia Commons throttles bursts; pace downloads to avoid HTTP 429.
  const gapMs=2000;
  const waitMs=Math.max(0,gapMs-(Date.now()-lastAssetRequestAt));
  if(waitMs)await new Promise(resolve=>setTimeout(resolve,waitMs));
  lastAssetRequestAt=Date.now();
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
  const name="asset-"+index+ext;const path=resolve("public",name);
  await mkdir("public",{recursive:true});await writeFile(path,Buffer.from(await res.arrayBuffer()));
  const localized={path,publicPath:"/"+name};downloadedUrlCache.set(String(raw),localized);
  return localized;
 }
 const candidates=[resolve(root,String(raw)),resolve(root,basename(String(raw))),resolve(String(raw))];
 for(const p of candidates)if(await exists(p)){
  await mkdir("public",{recursive:true});
  const name="zip-"+index+extname(p);const target=resolve("public",name);
  if(p!==target)await copyFile(p,target);
  return {path:target,publicPath:"/"+name};
 }
 return null;
}
function splitNarration(text,maxWords=12){
 const sentences=String(text||"").match(/[^.!?]+[.!?]?/g)||[String(text||"")];
 const out=[];
 for(const sentence of sentences){
  const words=sentence.trim().split(/\\s+/).filter(Boolean);
  while(words.length>maxWords){
   let cut=maxWords;
   for(let i=Math.min(maxWords,words.length-1);i>=8;i--)if(/,$/.test(words[i-1])){cut=i;break;}
   out.push(words.splice(0,cut).join(" "));
  }
  if(words.length)out.push(words.join(" "));
 }
 const merged=[];
 for(const part of out){
  if(merged.length&&(merged[merged.length-1].match(/\\S+/g)||[]).length+(part.match(/\\S+/g)||[]).length<=maxWords)merged[merged.length-1]+=" "+part;
  else merged.push(part);
 }
 return merged;
}
async function wavDuration(path){
 const child=spawn("ffprobe",["-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",path]);
 let output="";
 child.stdout.on("data",chunk=>output+=chunk);
 const code=await new Promise((ok,fail)=>{child.on("error",fail);child.on("close",ok)});
 const duration=Number(output.trim());
 if(code!==0||!Number.isFinite(duration)||duration<=0)throw new Error("Could not measure narration audio duration: "+path);
 return duration;
}

async function voice(text,id){
 const path=resolve("public","narration-"+id+".wav");
 const child=spawn("espeak-ng",["-v","en-us","-s","155","-w",path,String(text)],{stdio:"inherit"});
 const code=await new Promise((ok,fail)=>{child.on("error",fail);child.on("close",ok)});
 if(code!==0||!(await exists(path)))throw new Error("Local espeak-ng narration failed for scene "+id);
 return {path,publicPath:"/"+basename(path),durationSeconds:await wavDuration(path)};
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
 const queries=[...new Set([query,clean,clean.split(" ").filter(w=>w.length>3).slice(-3).join(" ")].filter(Boolean))];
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
 const path=resolve("public",name);
 const download=await fetchWithRetry(selected.info.url);
 await mkdir("public",{recursive:true});
 await writeFile(path,Buffer.from(await download.arrayBuffer()));
 const license=licenseName(selected)||"License not identified";
 const artist=String(selected.meta.Artist?.value??"").replace(/<[^>]+>/g,"").trim();
 return {path,publicPath:"/"+name,asset:{assetId:"commons-"+index,source:"Wikimedia Commons",sourceUrl:"https://commons.wikimedia.org/wiki/"+encodeURIComponent(selected.page.title.replace(/ /g,"_")),creator:artist,licenseReference:license+" — "+String(selected.meta.LicenseUrl?.value??"https://commons.wikimedia.org/wiki/Commons:Licensing"),localPath:path,publicPath:"/"+name,mimeType:selected.info.mime}};
}

const root="extracted";
const director=JSON.parse(await readFile(resolve(root,"director_blueprint.json"),"utf8"));
const manifest=JSON.parse(await readFile(resolve(root,"asset_manifest.json"),"utf8"));
const scenes=arr(director.scenes??director.blueprint?.scenes);
if(!scenes.length)throw new Error("director_blueprint.json has no scenes[] array; cannot safely infer a timeline.");
const listed=arr(manifest.assets??manifest.items??manifest.media??manifest.files??manifest);
const assets=[],renderScenes=[];
await mkdir("public/project",{recursive:true});await mkdir("public",{recursive:true});
for(let i=0;i<scenes.length;i++){
 const s=scenes[i],id=String(first(s.id,s.sceneId,"scene-"+(i+1))).replace(/[^a-zA-Z0-9_-]/g,"-");
 const visualQuery=String(first(s.visualQuery,s.visual_query,s.visual?.searchQuery,s.visual?.search_query,s.visual?.query,s.visual?.description,s.visual?.prompt,s.visual?.title,s.visualDescription,s.visual_description,s.title,s.description,"")).trim();
 const duration=Number(first(s.durationSeconds,s.duration_seconds,s.duration,8));
 if(!Number.isFinite(duration)||duration<2||duration>180)throw new Error("Invalid duration for scene "+id);
 const assetRef=first(s.assetId,s.asset_id,s.visual?.assetId,s.visual?.asset_id,s.asset);
 const match=listed.find(a=>String(first(a.assetId,a.id,a.name,a.filename))===String(assetRef)) ??
  listed.find(a=>String(first(a.sceneId,a.scene_id))===id) ?? listed[i];
 const curated=null;
 let media=null;
 if(match){console.log("Using director manifest visual for "+id+": "+String(first(match.sourceUrl,match.url,"source not recorded"))+" ["+String(first(match.licenseReference,match.license,"license not recorded"))+"]");try{media=await localizeAsset(match,root,i);}catch(error){console.warn("Manifest asset unavailable for "+id+": "+error.message);}}
 if(!media&&curated){try{media=await localizeAsset({url:curated.url},root,i);}catch(error){console.warn("Curated asset unavailable for "+id+"; trying Commons fallback: "+error.message);}}
 if(!media&&s.visual?.src)media=await localizeAsset({src:s.visual.src},root,i);
 if(!media&&visualQuery){
  const commons=await acquireCommons(visualQuery,i,true);
  if(commons){media={path:commons.path,publicPath:commons.publicPath};assets.push(commons.asset);}
 }
 if(!media&&visualQuery&&process.env.PEXELS_API_KEY){
  const got=await acquirePexelsClip({query:visualQuery,apiKey:process.env.PEXELS_API_KEY,outputDirectory:"public"});
  media={path:got.localPath,publicPath:got.publicPath};assets.push(got);
 }
 if(!media)throw new Error("No suitable licensed video/image was found for scene "+id+". Add a licensed media file/URL to asset_manifest.json or configure PEXELS_API_KEY.");
 const narration=String(first(s.narration,s.voiceover,s.script,s.audio?.narration,"")).trim();
 if(!narration)throw new Error("Scene "+id+" has no narration text; refusing to create a silent placeholder.");
 const chunks=arr(s.narrationChunks).length?arr(s.narrationChunks):splitNarration(narration);
 const audio=[],captions=[];let narrationCursor=0;
 for(let chunkIndex=0;chunkIndex<chunks.length;chunkIndex++){
  const chunk=String(chunks[chunkIndex]).trim();if(!chunk)continue;
  const chunkId=id+"-"+String(chunkIndex+1).padStart(2,"0");
  const spoken=await voice(chunk,chunkId);
  if(narrationCursor+spoken.durationSeconds>duration+0.15)throw new Error("Narration exceeds scene duration for "+id+" at paragraph "+(chunkIndex+1)+": "+(narrationCursor+spoken.durationSeconds).toFixed(2)+"s > "+duration+"s");
  audio.push({src:spoken.publicPath,startSeconds:narrationCursor,durationSeconds:spoken.durationSeconds,volume:1,fadeInSeconds:.025,fadeOutSeconds:.04});
  captions.push({startSeconds:narrationCursor,endSeconds:narrationCursor+spoken.durationSeconds,text:chunk});
  assets.push({assetId:"voice-"+chunkId,source:"Local espeak-ng TTS (5-second narration paragraph)",sourceUrl:"https://github.com/espeak-ng/espeak-ng",licenseReference:"Review installed voice/data licensing before publication",localPath:spoken.path,publicPath:spoken.publicPath});
  narrationCursor+=spoken.durationSeconds;
 }
 const ext=extname(media.path).toLowerCase();
 const kind=[".png",".jpg",".jpeg",".webp"].includes(ext)?"image":"video";
 const visual={kind,src:media.publicPath,title:s.visual?.title??s.title??"",subtitle:s.visual?.subtitle??s.subtitle??"",eyebrow:s.visual?.eyebrow??s.eyebrow??""};
 renderScenes.push({id,durationSeconds:duration,visual,motion:s.motion??{enter:"rise-fade",scaleFrom:1.04},transition:s.transition??{kind:"fade",durationFrames:12},style:s.style??{},captions,audio});
 assets.push({assetId:"scene-media-"+id,source:String(first(curated?.source,match?.source,"ZIP asset manifest")),sourceUrl:String(first(curated?.sourceUrl,match?.sourceUrl,match?.url,"user-supplied ZIP asset")),licenseReference:String(first(curated?.licenseReference,match?.licenseReference,match?.license,"User-supplied asset; verify rights before publication")),localPath:media.path,publicPath:media.publicPath});
}
const durationSeconds=renderScenes.reduce((n,s)=>n+s.durationSeconds,0);
const soundtrack=await generateAmbientScore({durationSeconds,outputPath:"public/original-ambient.wav"});
assets.push({assetId:"original-ambient-score",source:"Original procedural audio",sourceUrl:"https://github.com/a2023a10a7-dotcom/YouTube-",licenseReference:"Generated locally by project; review before publication",localPath:soundtrack.path,publicPath:soundtrack.publicPath});
const title=String(first(director.title,director.project?.title,"Documentary"));
const blueprint={title,scenes:renderScenes,assets,soundtrack};
await writeFile("public/project/props.json",JSON.stringify({scenes:renderScenes,soundtrack:{src:soundtrack.publicPath,volume:.22,duckingVolume:.1,fadeInSeconds:4,fadeOutSeconds:5}},null,2)+"\n");
await writeFile("public/project/blueprint.json",JSON.stringify(blueprint,null,2)+"\n");
console.log(JSON.stringify({title,sceneCount:renderScenes.length,assetCount:assets.length,durationSeconds,voice:"local espeak-ng",openAIUsed:false},null,2));
