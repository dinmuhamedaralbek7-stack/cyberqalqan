/* ---------- CyberQalqan өз ИИ моделі (офлайн, телефон/браузер ішінде) ----------
   Python cq_features.py және Android CqModel.kt-пен БІРДЕЙ алгоритм. */
const CQML=(function(){
 const NONBMP=/[\u{10000}-\u{10FFFF}]/gu, WORD=/[\p{L}\p{N}\p{M}_]+/gu, IP=/^\d{1,3}(\.\d{1,3}){3}$/;
 const enc=new TextEncoder();
 function fnv(s){ let h=0x811c9dc5; const b=enc.encode(s); for(let i=0;i<b.length;i++){ h^=b[i]; h=Math.imul(h,0x01000193)>>>0; } return h>>>0; }
 function norm(s){ return s.toLowerCase().replace(NONBMP,"").replace(/ё/g,"е").replace(/[0-9]/g,"0"); }
 function textFeats(s){
  s=norm(s); const words=s.match(WORD)||[]; const out=[];
  for(const w of words){ out.push("w:"+w); const p=Array.from(" "+w+" ");
   for(const n of [3,4,5]) for(let i=0;i+n<=p.length;i++) out.push("c:"+p.slice(i,i+n).join("")); }
  for(let i=0;i+1<words.length;i++) out.push("b:"+words[i]+"_"+words[i+1]);
  return out;
 }
 function urlParts(u){
  u=u.trim().toLowerCase().replace(NONBMP,"").replace(/^[a-z][a-z0-9+.-]*:\/\//,"");
  if(u.startsWith("www.")) u=u.slice(4);
  let cut=u.length; for(const ch of "/?#"){ const k=u.indexOf(ch); if(k!==-1&&k<cut) cut=k; }
  let host=u.slice(0,cut); const path=u.slice(cut);
  if(host.includes("@")) host=host.split("@").pop();
  host=host.split(":")[0];
  return [host,path];
 }
 function urlFeats(u){
  const raw=u.trim().toLowerCase(); const [host,path]=urlParts(u); const out=[];
  const labels=host.split(".").filter(Boolean); const tld=labels.length?labels[labels.length-1]:"";
  out.push("t:"+tld);
  const hp=Array.from("^"+host+"$");
  for(const n of [3,4,5]) for(let i=0;i+n<=hp.length;i++) out.push("h:"+hp.slice(i,i+n).join(""));
  for(const w of host.split(/[.\-]/)) if(w) out.push("hw:"+w.replace(/[0-9]/g,"0"));
  const p=path.slice(0,60).replace(/[0-9]/g,"0");
  for(const w of p.split(/[^a-z0-9а-яәғқңөұүһі]+/)) if(w) out.push("pw:"+w);
  const pa=Array.from(p); for(let i=0;i+3<=pa.length;i++) out.push("p:"+pa.slice(i,i+3).join(""));
  if(IP.test(host)) out.push("f:ip");
  if(raw.includes("@")) out.push("f:at");
  if(labels.length>=4) out.push("f:deepsub");
  if((host.match(/-/g)||[]).length>=2) out.push("f:hyph2");
  if(/\d/.test(host)) out.push("f:hostdigit");
  if(Array.from(raw).length>75) out.push("f:long");
  if(path.length<=1) out.push("f:nopath");
  if(host.includes("xn--")) out.push("f:puny");
  out.push("f:labels"+Math.min(labels.length,5));
  return out;
 }
 function prep(m){ const W=new Map(); for(let i=0;i<m.idx.length;i++) W.set(m.idx[i],m.w[i]); return {D:m.D,bias:m.bias,scale:m.scale,W}; }
 function score(M,feats){
  const seen=new Map(); for(const f of feats){ const i=fnv(f)%M.D; if(!seen.has(i)) seen.set(i,f); }
  const v=seen.size?1/Math.sqrt(seen.size):0; let z=M.bias; const contrib=[];
  for(const [i,f] of seen){ const w=M.W.get(i); if(w){ const c=w/M.scale*v; z+=c; contrib.push([f,c]); } }
  return {p:1/(1+Math.exp(-z)), contrib};
 }
 // Түсіндірме: қай сөздер/белгілер шешімге ең көп әсер етті
 function explainText(contrib){
  const by=new Map();
  for(const [f,c] of contrib){ let key=null;
   if(f.startsWith("w:")) key=f.slice(2); else if(f.startsWith("b:")) key=f.slice(2).replace("_"," ");
   if(key) by.set(key,(by.get(key)||0)+c); }
  return [...by].filter(x=>x[1]>0 && /\p{L}/u.test(x[0]) && !/0/.test(x[0]) && Array.from(x[0]).length>=3).sort((a,b)=>b[1]-a[1]).slice(0,4).map(x=>x[0]);
 }
 function explainUrl(contrib){
  const NAMES={"f:ip":"IP-мекенжай","f:at":"«@» белгісі","f:deepsub":"көп субдомен","f:hyph2":"көп сызықша","f:hostdigit":"доменде сан","f:long":"тым ұзын","f:puny":"punycode"};
  const out=[];
  for(const [f,c] of contrib.slice().sort((a,b)=>b[1]-a[1])){ if(c<=0) break;
   let k=null; if(f.startsWith("t:")) k="."+f.slice(2); else if(f.startsWith("hw:")||f.startsWith("pw:")) k=f.split(":")[1]; else if(NAMES[f]) k=NAMES[f];
   if(k && /\p{L}/u.test(k) && !out.includes(k) && !out.includes("."+k) && !out.includes(k.replace(/^\./,""))) out.push(k); if(out.length>=4) break; }
  return out;
 }
 let SMS=null, URLM=null, loading=null;
 function load(getJson){
  if(loading) return loading;
  loading=Promise.all([getJson("sms"),getJson("url")]).then(([a,b])=>{ SMS=prep(a); URLM=prep(b); return true; }).catch(()=>{ loading=null; return false; });
  return loading;
 }
 return {
  load, ready:()=>!!(SMS&&URLM), textFeats, urlFeats, fnv,
  sms(t){ if(!SMS||!t) return null; const r=score(SMS,textFeats(t)); return {p:r.p, why:explainText(r.contrib)}; },
  url(u){ if(!URLM||!u) return null; const r=score(URLM,urlFeats(u)); return {p:r.p, why:explainUrl(r.contrib)}; },
  _raw:(kind,s)=>score(kind==="sms"?SMS:URLM, kind==="sms"?textFeats(s):urlFeats(s)).p
 };
})();
if(typeof module!=="undefined") module.exports=CQML;
