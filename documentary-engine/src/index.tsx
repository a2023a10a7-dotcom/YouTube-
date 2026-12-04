import React from "react";
import {Composition, registerRoot, Video, Img, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate, Sequence} from "remotion";

type Scene = {title?:string; narration?:string; duration_seconds:number; media_file:string; media_type:"video"|"image"; voice_file?:string; subtitle?:string; transition_seconds?:number};
type Props = {scenes:Scene[]; music_file?:string; fps:number};
const Documentary:React.FC<Props>=({scenes,music_file,fps})=>{
  let cursor=0;
  const sequences=scenes.map((s,i)=>{const from=cursor; const duration=Math.max(1,Math.round(s.duration_seconds*fps)); cursor+=duration; return {s,i,from,duration};});
  const frame=useCurrentFrame();
  const {width,height}=useVideoConfig();
  return <div style={{flex:1,backgroundColor:"#080b10",color:"white",fontFamily:"Arial, sans-serif"}}>
    {sequences.map(({s,i,from,duration})=><Sequence key={i} from={from} durationInFrames={duration}>
      <SceneLayer scene={s} duration={duration} width={width} height={height}/>
    </Sequence>)}
    {music_file?<Audio src={staticFile(music_file)} volume={0.16}/>:null}
  </div>;
};
const SceneLayer:React.FC<{scene:Scene;duration:number;width:number;height:number}>=({scene,duration,width,height})=>{
  const f=useCurrentFrame();
  const opacity=interpolate(f,[0,12,duration-12,duration],[0,1,1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
  const scale=interpolate(f,[0,duration],[1,1.08],{extrapolateRight:"clamp"});
  return <div style={{width,height,overflow:"hidden",position:"relative",background:"#080b10",opacity}}>
    {scene.media_type==="video"?<Video src={staticFile(scene.media_file)} muted style={{width:"100%",height:"100%",objectFit:"cover",transform:`scale(${scale})`}}/>:<Img src={staticFile(scene.media_file)} style={{width:"100%",height:"100%",objectFit:"cover",transform:`scale(${scale})`}}/>}
    {scene.voice_file?<Audio src={staticFile(scene.voice_file)}/>:null}
    <div style={{position:"absolute",inset:0,background:"linear-gradient(180deg,rgba(0,0,0,.05) 35%,rgba(0,0,0,.78) 100%)"}}/>
    <div style={{position:"absolute",left:90,right:90,bottom:100,textAlign:"center",textShadow:"0 3px 14px #000"}}>
      {scene.title?<div style={{fontSize:28,letterSpacing:5,color:"#e8bd72",marginBottom:18,fontWeight:700}}>{scene.title.toUpperCase()}</div>:null}
      {scene.subtitle?<div style={{fontSize:42,lineHeight:1.25,fontWeight:700,background:"rgba(0,0,0,.38)",padding:"14px 22px",borderRadius:8}}>{scene.subtitle}</div>:null}
    </div>
  </div>;
};
const Root:React.FC=()=>{
  const data=JSON.parse(require("fs").readFileSync("public/production.json","utf8")) as Props;
  const total=data.scenes.reduce((n,s)=>n+Math.round(s.duration_seconds*data.fps),0);
  return <Composition id="Documentary" component={Documentary} durationInFrames={total} fps={data.fps||30} width={1920} height={1080} defaultProps={data}/>;
};
registerRoot(Root);