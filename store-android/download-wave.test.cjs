const assert=require('node:assert/strict');
const fs=require('node:fs');
const http=require('node:http');
const path=require('node:path');
const {chromium}=require('playwright');

(async()=>{
 const html=fs.readFileSync(path.join(__dirname,'app/src/main/assets/index.html'));
 const server=http.createServer((req,res)=>{res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html)});
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({headless:true,...(process.env.BECHIR_CHROMIUM?{executablePath:process.env.BECHIR_CHROMIUM,args:['--no-sandbox']}:{})});
 try{
  for(const reducedMotion of ['no-preference','reduce']){
   const page=await browser.newPage({viewport:{width:360,height:780},deviceScaleFactor:2,isMobile:true,hasTouch:true,reducedMotion});
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
   await page.addInitScript(()=>{
    window.fixture={state:'running',bytes:37,total:100,app:{kind:'available'}};
    window.cancelCount=0;window.discardCount=0;
    window.BechirDownloads={discard:()=>{window.discardCount++;window.fixture={state:'idle',bytes:0,total:-1,app:{kind:'available'}};return JSON.stringify({status:window.fixture})},snapshot:()=>JSON.stringify({'1':window.fixture}),cancel:()=>{window.cancelCount++;window.fixture={state:'idle',bytes:0,total:-1,app:{kind:'available'}};return JSON.stringify({status:window.fixture})}};
   });
   await page.goto('http://127.0.0.1:'+server.address().port+'/#app-1');
   const track=page.locator('#transferTrack'),fill=page.locator('#transferFill'),panel=page.locator('#transferPanel');
   await panel.waitFor();
   assert.equal(await track.getAttribute('aria-valuenow'),'37');
   assert.equal(await page.locator('#transferPercent').textContent(),'37%');
   const canvas=page.locator('#transferWave');
   const style=()=>fill.evaluate(e=>({width:e.style.width,animation:getComputedStyle(e).animationName,color:getComputedStyle(e,'::after').backgroundColor}));
   const set=async(state,bytes,total)=>page.evaluate(({state,bytes,total})=>{window.fixture={state,bytes,total,app:{kind:'available'}};refreshTransfers()},{state,bytes,total});
   // Inspect painted pixels, not merely CSS. The rounded outer tip must
   // meet the actual progress width without crossing it, on every screen.
   const pixels=()=>canvas.evaluate(c=>{
    const {width:w,height:h}=c,bytes=c.getContext('2d').getImageData(0,0,w,h).data;
    let end=-1,start=w,count=0;
    for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(bytes[(y*w+x)*4+3]>16){end=Math.max(end,x);start=Math.min(start,x);count++}
    return {end:(end+1)/w,start:start/w,count,data:c.toDataURL()};
   });
   async function verifyEdge(value){
    assert.equal(await track.getAttribute('aria-valuenow'),String(value));
    assert.equal((await style()).width,value+'%');
    // Keep the production CSP intact: Playwright's waitForFunction uses eval.
    let settled=false;
    for(let attempt=0;attempt<60;attempt++){
     settled=await page.evaluate(v=>{
      const track=document.querySelector('#transferTrack'),fill=document.querySelector('#transferFill');
      return track.classList.contains('wave-active')&&Math.abs(fill.getBoundingClientRect().width-track.clientWidth*v/100)<.7;
     },value);
     if(settled)break;
     await new Promise(resolve=>setTimeout(resolve,40));
    }
    assert.ok(settled,'progress edge settles at '+value+'%');
    await page.waitForTimeout(80);
    const p=await pixels();
    assert.ok(p.count>0,'wave contains real pixels');
    assert.ok(p.start<.01,'tail starts at track origin');
    assert.ok(p.end<=value/100+.006&&p.end>=value/100-.012,'rounded head follows real progress: '+p.end+' expected '+value/100);
    return p;
   }
   const first=await verifyEdge(37);
   // Detect the anchored zigzag geometry on a long enough track.
   const geometry=await canvas.evaluate(c=>{
    const {width:w,height:h}=c,d=c.getContext('2d').getImageData(0,0,w,h).data;
    const ys=[];
    for(let x=8;x<Math.floor(w*.34);x+=4){let n=0,s=0;for(let y=0;y<h;y++)if(d[(y*w+x)*4+3]>80){s+=y;n++}if(n)ys.push(s/n)}
    let turns=0;
    for(let i=1;i<ys.length-1;i++)if((ys[i]-ys[i-1])*(ys[i+1]-ys[i])<0)turns++;
    return {height:h,span:Math.max(...ys)-Math.min(...ys),turns};
   });
   assert.ok(geometry.span>geometry.height*.40,'clear tall zigzag peaks: '+JSON.stringify(geometry));
   assert.ok(geometry.turns>=2,'multiple zigzag peaks: '+JSON.stringify(geometry));
   await page.waitForTimeout(270);
   const next=await pixels();
   if(reducedMotion==='reduce')assert.equal(next.data,first.data,'reduced motion freezes the wave');
   else assert.notEqual(next.data,first.data,'forward highlight travels within the fixed zigzag');
   await set('running',68,100);const advanced=await verifyEdge(68);assert.ok(advanced.end>first.end);
   // Slow-down or a retry cannot paint a tip past the new real limit.
   await set('running',21,100);await verifyEdge(21);
   await set('running',1,100);await verifyEdge(1);
   await set('running',0,100);assert.equal(await canvas.isVisible(),false);assert.equal(await page.evaluate(()=>waveFrame),0);
   await set('running',68,100);await verifyEdge(68);
   await page.setViewportSize({width:800,height:1100});await verifyEdge(68);
   await page.setViewportSize({width:360,height:780});await verifyEdge(68);
   await set('paused',68,100);assert.equal(await canvas.isVisible(),false);assert.equal(await page.evaluate(()=>waveFrame),0);assert.equal((await style()).width,'68%');
   await set('running',5,-1);assert.equal(await track.getAttribute('aria-valuenow'),null);assert.equal(await page.locator('#transferPercent').textContent(),'');assert.equal(await canvas.isVisible(),false);
   assert.equal((await style()).animation,reducedMotion==='reduce'?'none':'transfer-slide');
   await set('ready',100,100);assert.equal(await track.getAttribute('aria-valuenow'),'100');assert.equal(await canvas.isVisible(),true);assert.equal(await page.evaluate(()=>waveFrame),0);assert.equal(await page.locator('#dialogDownload').textContent(),'تثبيت التطبيق');
   const green=await canvas.evaluate(c=>{const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i+3]>180&&d[i]===29&&d[i+1]===153&&d[i+2]===103)n++;return n});
   assert.ok(green>50,'completed zigzag stays green');const done=await pixels();await page.waitForTimeout(200);assert.equal((await pixels()).data,done.data,'100% frozen');
   assert.equal(await track.evaluate(e=>getComputedStyle(e).backgroundImage),'none');
   assert.equal(await page.locator('#transferCancel').textContent(),'حذف ملف التنزيل');
   page.once('dialog',d=>d.accept());await page.locator('#transferCancel').click();assert.equal(await page.evaluate(()=>window.discardCount),1);assert.equal(await panel.isVisible(),false);
   await set('failed',50,100);assert.equal(await track.isVisible(),false);
   await set('running',35,100);await verifyEdge(35);
   if(process.env.BECHIR_WAVE_SCREENSHOT&&reducedMotion==='no-preference')await page.locator('#transferPanel').screenshot({path:process.env.BECHIR_WAVE_SCREENSHOT});
   await page.locator('#dialogClose').click();assert.equal(await page.evaluate(()=>waveFrame),0,'no animation outside details');
   await page.goto('http://127.0.0.1:'+server.address().port+'/#app-1');
   await panel.waitFor();await set('running',35,100);await page.locator('#transferCancel').click();assert.equal(await page.evaluate(()=>window.cancelCount),1);assert.equal(await panel.isVisible(),false);
   assert.deepEqual(errors,[]);await page.close();
  }
  console.log('PASS BECHIR Flow with real UI: rounded edge follows progress; animated and reduced motion; zero and narrow progress; phone/tablet; unknown, paused, ready, failure, cancel, detail close.');
 }finally{await browser.close();server.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
