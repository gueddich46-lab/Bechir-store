import assert from 'node:assert/strict';
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let target;
for(let i=0;i<100;i++){try{target=(await(await fetch('http://127.0.0.1:9222/json/list')).json()).find(x=>x.type==='page'&&x.url.includes('proposed-mobile-review'));if(target)break}catch{}await sleep(250)}
assert(target);
const ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
let id=0;const pending=new Map();ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}});
async function call(method,params={}){const n=++id;return new Promise((r,j)=>{const t=setTimeout(()=>j(Error('CDP timeout')),15000);pending.set(n,x=>{clearTimeout(t);if(x.error)j(Error(JSON.stringify(x.error)));else r(x.result)});ws.send(JSON.stringify({id:n,method,params}))})}
async function evalJS(expression){const r=await call('Runtime.evaluate',{expression,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value}
try{
  for(let i=0;i<100;i++){try{if(await evalJS("document.body?.dataset.ready==='1'"))break}catch{}await sleep(200)}
  assert(await evalJS("document.body?.dataset.ready==='1'"));
  const summary=await evalJS("({verses:d.entries.length,targets:d.entries.reduce((n,e)=>n+e.targets,0)})");
  assert.deepEqual(summary,{verses:58,targets:66});
  const checked=[];
  const viewports=[[320,568],[360,800],[390,844],[600,960],[768,1024],[1024,768],[1280,800]];
  for(const [width,height] of viewports){
    await call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:true});
    for(let i=0;i<58;i++){
      const res=await evalJS(`(()=>{show(${i});const el=document.getElementById('verse'),e=d.entries[${i}],uses=[...el.querySelectorAll('use')];const snapshot=()=>JSON.stringify(uses.map(u=>[u.getAttribute('href'),u.getAttribute('transform'),u.getBBox().width,u.getBBox().height]));const original=snapshot();const inks=uses.map(u=>+u.dataset.ink);const rgb=['rgb(23, 27, 25)','rgb(165, 163, 164)','rgb(154, 16, 64)'];const dark=['rgb(232, 238, 233)','rgb(185, 196, 193)','rgb(255, 145, 184)'];const lightOk=uses.every((u,j)=>getComputedStyle(u).fill===rgb[inks[j]]);document.getElementById('night').click();const nightOk=uses.every((u,j)=>getComputedStyle(u).fill===dark[inks[j]]);document.getElementById('toggle').click();const monoOk=uses.every(u=>getComputedStyle(u).fill===dark[0]);document.getElementById('toggle').click();document.getElementById('night').click();const same=snapshot()===original;const visible=uses.every(u=>u.getBBox().width>0&&u.getBBox().height>0);const fits=document.documentElement.scrollWidth<=window.innerWidth+1;const size=document.getElementById('size');size.value='52';size.dispatchEvent(new Event('input'));const zoomFits=document.documentElement.scrollWidth<=window.innerWidth+1&&getComputedStyle(el).fontSize==='52px';size.value='36';size.dispatchEvent(new Event('input'));return {ok:lightOk&&nightOk&&monoOk&&same&&visible&&fits&&zoomFits&&el.getAttribute('aria-label')===e.plain,colors:inks.filter(v=>v>0).length,ref:e.ref}})()`);
      assert(res.ok,JSON.stringify({width,i,res}));assert(res.colors>0,res.ref);checked.push([width,height,res.ref]);
    }
    assert(await evalJS("(()=>{let s=document.getElementById('size');s.value='52';s.dispatchEvent(new Event('input'));const ok=getComputedStyle(v).fontSize==='52px'&&document.documentElement.scrollWidth<=window.innerWidth+1;s.value='36';s.dispatchEvent(new Event('input'));return ok})()"));
  }
  await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  assert(await evalJS("(()=>{show(0);document.getElementById('next').click();const a=v.dataset.ref===d.entries[1].ref;document.getElementById('prev').click();return a&&v.dataset.ref===d.entries[0].ref})()"));
  await evalJS("document.getElementById('night').click();location.reload()");
  let persisted=false;for(let i=0;i<100;i++){try{persisted=await evalJS("document.body.dataset.ready==='1'&&document.documentElement.classList.contains('night')")}catch{}if(persisted)break;await sleep(200)}assert(persisted);
  await evalJS("document.getElementById('night').click()");
  console.log(JSON.stringify({...summary,viewports,verseViewportChecks:checked.length,glyphGeometryUnchangedOnToggle:true,nightPalette:true,monochrome:true,fontSize:true,navigation:true,nightPersistence:true,physicalDeviceTest:false,reviewApproved:false}));
}finally{ws.close()}
