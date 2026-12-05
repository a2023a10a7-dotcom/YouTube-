import React from "react";
import productionData from "../public/production.json";
import {Composition,registerRoot,Video,Img,Audio,staticFile,useCurrentFrame,interpolate,Sequence} from "remotion";
type Shot={media_file:string;media_type:"video"|"image";camera_movement?:string;visual_disclosure?:string};
type Scene={title?:string;narration?:string;duration_seconds:number;voice_file?:string;subtitle?:string;shots:Shot[]};
type Props={scenes:Scene[];music_file?:string;fps:number};
const SCENE_OVERLAP=.4,SHOT_OVERLAP=.25;
const Documentary:React.FC<Props>=({scenes,music_file,fps})=>{
 const frame=useCurrentFrame(),overlap=Math.round(SCENE_OVERLAP*fps);let cursor=0;
 const seq=scenes.map((scene,i)=>{const from=cursor,duration=Math.max(1,Math.round(scene.duration_seconds*fps));cursor+=Math.max(1,duration-overlap);return {scene,i,from,duration};});
 const speaking=seq.some(x=>Boolean(x.scene.voice_file)&&frame>=x.from&&frame<x.from+x.duration);
 return <div style={{flex:1,backgroundColor:"#080b10",color:"white",fontFamily:"Arial,sans-serif"}}>
  {seq.map(x=><Sequence key={x.i} from={x.from} durationInFrames={x.duration}><ParagraphLayer scene={x.scene} duration={x.duration} fps={fps}/></Sequence>)}
  {music_file?<Audio src={staticFile(music_file)} volume={speaking ? 0.035 : 0.11}/>:null}
 </div>;
};
const ParagraphLayer:React.FC<{scene:Scene;duration:number;fps:number}>=({scene,duration,fps})=>{
 const overlap=Math.round(SHOT_OVERLAP*fps),shots=scene.shots||[],shotDuration=Math.max(1,Math.round((duration+overlap*Math.max(0,shots.length-1))/Math.max(1,shots.length)));
 let cursor=0;const seq=shots.map((shot,i)=>{const from=cursor;cursor+=Math.max(1,shotDuration-overlap);return {shot,i,from};});
 const f=useCurrentFrame(),fade=Math.max(1,Math.round(.35*fps)),opacity=interpolate(f,[0,fade,duration-fade,duration],[0,1,1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
 return <div style={{width:"100%",height:"100%",position:"relative",overflow:"hidden",background:"#080b10",opacity}}>
  {seq.map(x=><Sequence key={x.i} from={x.from} durationInFrames={shotDuration}><ShotLayer shot={x.shot} duration={shotDuration} fps={fps}/></Sequence>)}
  {scene.voice_file?<Audio src={staticFile(scene.voice_file)}/>:null}
  <div style={{position:"absolute",inset:0,pointerEvents:"none",background:"linear-gradient(180deg,rgba(0,0,0,.08) 25%,rgba(0,0,0,.72) 100%)"}}/>
  {scene.title?<div style={{position:"absolute",left:86,top:72,padding:"14px 22px",background:"rgba(8,16,24,.76)",borderLeft:"5px solid #d6a65d",fontSize:28,fontWeight:800,letterSpacing:2,textShadow:"0 2px 10px #000"}}>{scene.title.toUpperCase()}</div>:null}
  {scene.subtitle?<div style={{position:"absolute",left:90,right:90,bottom:84,textAlign:"center",textShadow:"0 3px 14px #000"}}><div style={{display:"inline-block",maxWidth:"88%",fontSize:36,lineHeight:1.25,fontWeight:750,background:"rgba(5,10,16,.82)",border:"1px solid rgba(255,255,255,.2)",padding:"14px 24px",borderRadius:8}}>{scene.subtitle}</div></div>:null}
 </div>;
};
const ShotLayer:React.FC<{shot:Shot;duration:number;fps:number}>=({shot,duration,fps})=>{
 const f=useCurrentFrame(),fade=Math.max(1,Math.round(SHOT_OVERLAP*fps)),opacity=interpolate(f,[0,fade,duration-fade,duration],[0,1,1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
 const scale=interpolate(f,[0,duration],[1,1.075],{extrapolateRight:"clamp"}),pan=interpolate(f,[0,duration],[-1,1],{extrapolateRight:"clamp"});
 const transform=shot.camera_movement?.toLowerCase().includes("pan")?"scale("+scale+") translateX("+(pan*1.8)+"%)":"scale("+scale+")";
 return <div style={{position:"absolute",inset:0,overflow:"hidden",opacity}}>
  {shot.media_type==="video"?<Video src={staticFile(shot.media_file)} muted style={{width:"100%",height:"100%",objectFit:"cover",transform}}/>:<Img src={staticFile(shot.media_file)} style={{width:"100%",height:"100%",objectFit:"cover",transform}}/>}
  {shot.visual_disclosure?<div style={{position:"absolute",right:70,top:40,color:"rgba(255,255,255,.9)",fontSize:14,background:"rgba(0,0,0,.62)",padding:"8px 12px",borderRadius:4}}>{shot.visual_disclosure}</div>:null}
 </div>;
};
const Root:React.FC=()=>{
 const data=productionData as Props,fps=data.fps||30,overlap=Math.round(SCENE_OVERLAP*fps),durations=data.scenes.map(s=>Math.max(1,Math.round(s.duration_seconds*fps)));
 const total=Math.max(1,durations.reduce((n,d)=>n+d,0)-Math.max(0,durations.length-1)*overlap);
 return <Composition id="Documentary" component={Documentary} durationInFrames={total} fps={fps} width={1920} height={1080} defaultProps={data}/>;
};
registerRoot(Root);
