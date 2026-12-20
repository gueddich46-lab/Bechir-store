import assert from 'node:assert/strict';
import fs from 'node:fs';
const report=JSON.parse(fs.readFileSync(process.argv[2]));
assert(report.fullTextAndVectorGeometryIdentical&&report.pages===604);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));let target;
for(let i=0;i<120;i++){try{target=(await(await fetch('http://127.0.0.1:9222/json/list')).json()).find(x=>x.type==='page'&&x.url.includes('cumulative-vector-review'));if(target)break}catch{}await sleep(250)}
assert(target);
const ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
let id=0;const pending=new Map();ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}});
async function call(method,params={}){const n=++id;return new Promise((r,j)=>{const t=setTimeout(()=>j(Error('CDP timeout')),20000);pending.set(n,x=>{clearTimeout(t);if(x.error)j(Error(JSON.stringify(x.error)));else r(x.result)});ws.send(JSON.stringify({id:n,method,params}))})}
async function ev(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value}
try{
 let ready=false;for(let i=0;i<120;i++){try{ready=await ev("document.body?.dataset.reviewTest==='rendered'")}catch{}if(ready)break;await sleep(250)}assert(ready);
 const summary=await ev("({pages:d.pages.length,verses:d.pages.flat().length,words:d.pages.flat().reduce((a,r)=>a+r[2].length,0)})");
 assert.deepEqual(summary,{pages:604,verses:6236,words:77631});
 const pages=[...new Set([1,282,305,483,604,...report.affectedPages])];
 let checks=0;
 for(const [width,height] of [[320,568],[390,844],[768,1024],[1024,768],[1280,800]]){
  await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:true});
  for(const page of pages){
   const r=await ev(`(()=>{show(${page});const uses=[...document.querySelectorAll('.ayah use')];const snap=()=>JSON.stringify(uses.map(u=>[u.getAttribute('href'),u.getAttribute('transform'),u.getAttribute('fill')]));const a=snap();const visible=uses.every(u=>u.getBBox().width>0);const light=uses.every(u=>getComputedStyle(u).fill===('rgb('+u.getAttribute('fill').slice(1).match(/../g).map(x=>parseInt(x,16)).join(', ')+')'));document.getElementById('night').click();const dark=['#e8eee9','#ff91b8','#ff7676','#ffb36a','#f8d46d','#b9c4c1','#93daa1','#9abaff','#61d7ff'];const night=uses.every(u=>getComputedStyle(u).fill===('rgb('+dark[+u.dataset.ink].slice(1).match(/../g).map(x=>parseInt(x,16)).join(', ')+')'));document.getElementById('toggle').click();const mono=uses.every(u=>getComputedStyle(u).fill==='rgb(232, 238, 233)'&&(!u.dataset.overlay||getComputedStyle(u).display==='none'));document.getElementById('toggle').click();document.getElementById('night').click();const s=document.getElementById('size');s.value='52';s.dispatchEvent(new Event('input'));const zoom=getComputedStyle(document.querySelector('.ayah')).fontSize==='52px'&&document.documentElement.scrollWidth<=innerWidth+1;s.value='34';s.dispatchEvent(new Event('input'));return {ok:visible&&light&&night&&mono&&zoom&&a===snap()&&document.body.dataset.page===String(${page}),glyphs:uses.length,scroll:document.documentElement.scrollWidth,viewport:innerWidth}})()`);
   assert(r.ok,JSON.stringify({width,page,r}));checks++;
  }
 }
 console.log(JSON.stringify({...summary,viewports:5,pageViewportChecks:checks,pagesChecked:pages.length,nightAndMonochrome:true,zoom:true,geometryPreserved:true,physicalDeviceTest:false,reviewApproved:false}));
}finally{ws.close()}
