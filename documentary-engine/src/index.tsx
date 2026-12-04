import React from "react";
import productionData from "../public/production.json";
import {Composition, registerRoot, Video, Img, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate, Sequence} from "remotion";

type Scene = {title?:string; narration?:string; duration_seconds:number; media_file:string; media_type:"video"|"image"; voice_file?:string; subtitle?:string; shot_type?:string; camera_movement?:string; visual_disclosure?:string};
type Props = {scenes:Scene[]; music_file?:string; fps:number};
const OVERLAP_SECONDS=0.4;
const Documentary:React.FC<Props>=({scenes,music_file,fps})=>{
  const overlap=Math.round(OVERLAP_SECONDS*fps);
  let cursor=0;
  const sequences=scenes.map((s,i)=>{
    const from=cursor;
    const duration=Math.max(1,Math.round(s.duration_seconds*fps));
    cursor+=Math.max(1,duration-overlap);
    return {s,i,from,duration};
  });
  const total=Math.max(1,cursor+Math.round(OVERLAP_SECONDS*fps));
  const {width,height}=useVideoConfig();
  return <div style={{flex:1,backgroundColor:"#080b10",color:"white",fontFamily:"Arial, sans-serif"}}>
    {sequences.map(({s,i,from,duration})=><Sequence key={i} from={from} durationInFrames={duration}>
      <SceneLayer scene={s} duration={duration} width={width} height={height} fps={fps}/>
    </Sequence>)}
    {music_file?<MusicBed musicFile={music_file} shots={sequences}/>:null}
  </div>;
};
const MusicBed:React.FC<{musicFile:string;shots:{s:Scene;from:number;duration:number}[]}>=({musicFile,shots})=>{
  const frame=useCurrentFrame();
  const speaking=shots.some(({s,from,duration})=>Boolean(s.voice_file)&&frame>=from&&frame<from+duration-Math.round(0.5*30));
  return <Audio src={staticFile(musicFile)} volume={speaking?0.035:0.12}/>;
};
const SceneLayer:React.FC<{scene:Scene;duration:number;width:number;height:number;fps:number}>=({scene,duration,width,height,fps})=>{
  const f=useCurrentFrame();
  const fade=Math.max(1,Math.round(OVERLAP_SECONDS*fps));
  const opacity=interpolate(f,[0,fade,duration-fade,duration],[0,1,1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
  const scale=interpolate(f,[0,duration],[1,1.09],{extrapolateRight:"clamp"});
  const pan=interpolate(f,[0,duration],[-1,1],{extrapolateRight:"clamp"});
  const audioVolume=interpolate(f,[0,fade,duration-fade,duration],[0,1,1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
  const transform=scene.camera_movement?.toLowerCase().includes("pan")
    ? `scale(${scale}) translateX(${pan*1.8}%)`
    : `scale(${scale})`;
  return <div style={{width,height,overflow:"hidden",position:"relative",background:"#080b10",opacity}}>
    {scene.media_type==="video"
      ? <Video src={staticFile(scene.media_file)} muted style={{width:"100%",height:"100%",objectFit:"cover",transform}}/>
      : <Img src={staticFile(scene.media_file)} style={{width:"100%",height:"100%",objectFit:"cover",transform}}/>}
    {scene.voice_file?<Audio src={staticFile(scene.voice_file)} volume={audioVolume}/>:null}
    <div style={{position:"absolute",inset:0,background:"linear-gradient(180deg,rgba(0,0,0,.03) 28%,rgba(0,0,0,.72) 100%)"}}/>
    {scene.title?<div style={{position:"absolute",left:86,top:72,padding:"14px 22px",background:"rgba(8,16,24,.72)",borderLeft:"5px solid #d6a65d",fontSize:28,fontWeight:800,letterSpacing:2,textShadow:"0 2px 10px #000"}}>{scene.title.toUpperCase()}</div>:null}
    <div style={{position:"absolute",left:90,right:90,bottom:84,textAlign:"center",textShadow:"0 3px 14px #000"}}>
      {scene.subtitle?<div style={{display:"inline-block",maxWidth:"88%",fontSize:40,lineHeight:1.25,fontWeight:750,background:"rgba(5,10,16,.76)",border:"1px solid rgba(255,255,255,.16)",padding:"14px 24px",borderRadius:8}}>{scene.subtitle}</div>:null}
    </div>
    {scene.shot_type?<div style={{position:"absolute",left:86,bottom:34,color:"rgba(255,255,255,.75)",fontSize:16,letterSpacing:1.5,textTransform:"uppercase"}}>{scene.shot_type}</div>:null}
    {scene.visual_disclosure?<div style={{position:"absolute",right:70,top:40,color:"rgba(255,255,255,.82)",fontSize:14,background:"rgba(0,0,0,.55)",padding:"8px 12px",borderRadius:4}}>{scene.visual_disclosure}</div>:null}
  </div>;
};
const Root:React.FC=()=>{
  const data=productionData as Props;
  const overlap=Math.round(OVERLAP_SECONDS*(data.fps||30));
  const durations=data.scenes.map(s=>Math.max(1,Math.round(s.duration_seconds*(data.fps||30))));
  const total=Math.max(1,durations.reduce((n,d)=>n+d,0)-Math.max(0,durations.length-1)*overlap);
  return <Composition id="Documentary" component={Documentary} durationInFrames={total} fps={data.fps||30} width={1920} height={1080} defaultProps={data}/>;
};
registerRoot(Root);
