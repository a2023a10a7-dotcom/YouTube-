import { Bot, webhookCallback } from "grammy";
const json=(v,s=200)=>new Response(JSON.stringify(v),{status:s,headers:{"content-type":"application/json; charset=utf-8"}});
async function telegramApi(token,method,payload){
 const r=await fetch("https://api.telegram.org/bot"+token+"/"+method,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(payload)});
 const d=await r.json(); if(!r.ok||!d.ok)throw new Error(d.description||"Telegram HTTP "+r.status); return d.result;
}
async function dispatch(env,inputs){
 const r=await fetch("https://api.github.com/repos/"+env.GITHUB_REPOSITORY+"/actions/workflows/documentary-render.yml/dispatches",{
  method:"POST",headers:{authorization:"Bearer "+env.GITHUB_TOKEN,accept:"application/vnd.github+json","content-type":"application/json","x-github-api-version":"2022-11-28","user-agent":"Michkatt-Telegram-Production"},
  body:JSON.stringify({ref:env.PRODUCTION_BRANCH||"main",inputs})
 });
 if(r.status!==204)throw new Error("GitHub dispatch failed (HTTP "+r.status+"): "+(await r.text()).slice(0,400));
}
function parseSceneMessage(text){
 const lines=String(text||"").split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
 const title=(lines[0]||"").replace(/^\/render(?:@\w+)?\s*/i,"").trim()||"User-selected documentary scenes";
 const urls=[];
 for(const line of lines.slice(1)){
  const match=line.match(/^(.*?)\s*\|\s*(https:\/\/\S+)$/i),raw=match?match[2]:(line.match(/https:\/\/\S+/i)||[])[0];
  if(!raw)throw new Error("Each line after /render must contain a direct HTTPS media URL.");
  const u=new URL(raw); if(u.protocol!=="https:"||!u.hostname||u.username||u.password)throw new Error("Only public HTTPS media links are accepted.");
  urls.push({label:match?.[1]?.trim()||"Scene "+(urls.length+1),url:u.href});
 }
 if(!urls.length||urls.length>20)throw new Error("Supply between 1 and 20 media links.");
 return {title,urls};
}
function makeBot(env){
 const bot=new Bot(env.TELEGRAM_BOT_TOKEN),owner="8253589285";
 const authorized=ctx=>ctx.chat?.type==="private"&&String(ctx.from?.id)===String(env.ALLOWED_TELEGRAM_USER_ID||owner);
 bot.command("start",ctx=>ctx.reply("Michkatt — أرسل ملف JSON للإنتاج الكامل، أو استخدم /help."));
 bot.command("help",ctx=>ctx.reply("أرسل ملفاً بصيغة JSON يحتوي العنوان والسيناريو والمشاهد وروابط الوسائط وقرارات المخرج. سيُنشئ النظام التعليق الصوتي والترجمة ثم يرندر الفيديو ويرسله.\n\nأو استخدم /render عنوان ثم رابط HTTPS في كل سطر.\n\n/sendvideo URL لإرسال MP4 جاهز. راجع example-production-spec.json في المستودع لمعرفة صيغة الملف."));
 bot.command("whoami",ctx=>ctx.reply("Telegram user ID: "+ctx.from.id));
 bot.command("status",ctx=>ctx.reply(authorized(ctx)?"البوت متصل وحسابك مخوّل.":"هذا الحساب غير مخوّل."));
 bot.command("render",async ctx=>{
  if(!authorized(ctx))return ctx.reply("هذا الأمر متاح للحساب المخوّل فقط.");
  try{const p=parseSceneMessage("/render "+String(ctx.match||""));await dispatch(env,{topic:p.title,scene_urls:JSON.stringify(p.urls),production_spec:"",telegram_chat_id:String(ctx.chat.id)});await ctx.reply("استلمت "+p.urls.length+" رابطاً وأطلقت الإنتاج بهذه الوسائط حصراً.");}
  catch(e){await ctx.reply("لم أطلق الإنتاج: "+String(e.message||e).slice(0,700));}
 });
 bot.on("message:document",async ctx=>{
  if(!authorized(ctx))return ctx.reply("رفع ملفات الإنتاج متاح للحساب المخوّل فقط.");
  try{
   const doc=ctx.message.document;
   if(!doc.file_name?.toLowerCase().endsWith(".json"))throw new Error("أرسل ملف JSON بامتداد .json.");
   if((doc.file_size||0)>48000)throw new Error("حجم ملف JSON الأقصى 48 KB.");
   const file=await ctx.getFile(); if(!file.file_path)throw new Error("تعذر الحصول على مسار الملف من Telegram.");
   const response=await fetch("https://api.telegram.org/file/bot"+env.TELEGRAM_BOT_TOKEN+"/"+file.file_path);
   if(!response.ok)throw new Error("تعذر تنزيل الملف من Telegram (HTTP "+response.status+").");
   const raw=await response.text(); if(new TextEncoder().encode(raw).length>48000)throw new Error("ملف الإنتاج يتجاوز 48 KB.");
   const spec=JSON.parse(raw);
   if(!spec||typeof spec!=="object"||!Array.isArray(spec.scenes)||!Array.isArray(spec.assets))throw new Error("الملف يجب أن يحتوي مصفوفتَي scenes وassets.");
   const title=String(spec.title||spec.topic||"Documentary").slice(0,100);
   await dispatch(env,{topic:title,scene_urls:"",production_spec:raw,telegram_chat_id:String(ctx.chat.id)});
   await ctx.reply("استلمت ملف الإنتاج («"+title+"») وأرسلته إلى خط الإنتاج. سينشئ التعليق الصوتي والترجمة ثم يرندر الفيديو. لن يبحث عن وسائط بديلة.");
  }catch(e){await ctx.reply("لم أطلق الإنتاج: "+String(e.message||e).slice(0,700));}
 });
 bot.command("sendvideo",async ctx=>{
  if(!authorized(ctx))return ctx.reply("هذا الأمر متاح للحساب المخوّل فقط.");
  const url=String(ctx.match||"").trim().split(/\s+/)[0];let u;try{u=new URL(url)}catch{return ctx.reply("أرسل رابط MP4 مباشر بعد الأمر.");}
  if(u.protocol!=="https:"||!u.pathname.toLowerCase().endsWith(".mp4"))return ctx.reply("يجب أن يكون الرابط HTTPS مباشراً وينتهي بـ .mp4.");
  try{await dispatch(env,{video_url:u.href,telegram_chat_id:String(ctx.chat.id)});await ctx.reply("استلمت الرابط وأطلقت مهمة إرسال الفيديو.");}
  catch(e){await ctx.reply("تعذر إطلاق الإرسال: "+String(e.message||e).slice(0,500));}
 });
 return bot;
}
export default {async fetch(request,env){
 const url=new URL(request.url);
 if(request.method==="GET"&&url.pathname==="/health")return json({ok:true,service:"michkatt-telegram-production-ingest"});
 if((request.method==="GET"||request.method==="POST")&&url.pathname==="/setup/"+(env.SETUP_SECRET||"disabled")){
  if(!env.SETUP_SECRET||!env.WORKER_URL||!env.TELEGRAM_WEBHOOK_SECRET||!env.TELEGRAM_BOT_TOKEN)return json({ok:false,error:"Webhook setup secrets are incomplete."},503);
  try{return json({ok:true,webhook_set:await telegramApi(env.TELEGRAM_BOT_TOKEN,"setWebhook",{url:env.WORKER_URL,secret_token:env.TELEGRAM_WEBHOOK_SECRET,allowed_updates:["message"],drop_pending_updates:false})});}
  catch(e){return json({ok:false,error:String(e.message||e)},502);}
 }
 if(request.method!=="POST")return new Response("Not found",{status:404});
 if(!env.TELEGRAM_BOT_TOKEN||!env.TELEGRAM_WEBHOOK_SECRET)return json({ok:false,error:"Telegram secrets are not configured."},503);
 try{return await webhookCallback(makeBot(env),"cloudflare-mod",{secretToken:env.TELEGRAM_WEBHOOK_SECRET})(request);}
 catch(e){return json({ok:false,error:String(e.message||e)},500);}
}};