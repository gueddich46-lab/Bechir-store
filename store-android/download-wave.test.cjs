const assert=require('node:assert/strict');
const fs=require('node:fs');
const http=require('node:http');
const path=require('node:path');
const {chromium}=require('playwright');

(async()=>{
 const html=fs.readFileSync(path.join(__dirname,'app/src/main/assets/index.html'));
 const server=http.createServer((req,res)=>{res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html)});
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({headless:true});
 try{
  for(const reducedMotion of ['no-preference','reduce']){
   const page=await browser.newPage({viewport:{width:360,height:780},deviceScaleFactor:2,isMobile:true,hasTouch:true,reducedMotion});
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
   await page.addInitScript(()=>{
    window.fixture={state:'running',bytes:37,total:100,app:{kind:'available'}};
    window.cancelCount=0;
    window.BechirDownloads={snapshot:()=>JSON.stringify({'1':window.fixture}),cancel:()=>{window.cancelCount++;window.fixture={state:'idle',bytes:0,total:-1,app:{kind:'available'}};return JSON.stringify({status:window.fixture})}};
   });
   await page.goto('http://127.0.0.1:'+server.address().port+'/#app-1');
   const track=page.locator('#transferTrack'),fill=page.locator('#transferFill'),panel=page.locator('#transferPanel');
   await panel.waitFor();
   assert.equal(await track.getAttribute('aria-valuenow'),'37');
   assert.equal(await page.locator('#transferPercent').textContent(),'37%');
   const style=()=>fill.evaluate(e=>({width:e.style.width,animation:getComputedStyle(e).animationName,wave:getComputedStyle(e,'::after').animationName,mask:getComputedStyle(e,'::after').maskImage,color:getComputedStyle(e,'::after').backgroundColor}));
   assert.equal((await style()).width,'37%');
   assert.equal((await style()).wave,reducedMotion==='reduce'?'none':'bechir-wave-flow');
   assert.notEqual((await style()).mask,'none');
   const set=async(state,bytes,total)=>page.evaluate(({state,bytes,total})=>{window.fixture={state,bytes,total,app:{kind:'available'}};refreshTransfers()},{state,bytes,total});
   await set('running',68,100);assert.equal(await track.getAttribute('aria-valuenow'),'68');assert.equal((await style()).width,'68%');
   await set('paused',68,100);assert.equal((await style()).wave,'none');assert.equal((await style()).width,'68%');
   await set('running',5,-1);assert.equal(await track.getAttribute('aria-valuenow'),null);assert.equal(await page.locator('#transferPercent').textContent(),'');
   assert.equal((await style()).animation,reducedMotion==='reduce'?'none':'transfer-slide');
   await set('ready',100,100);assert.equal(await track.getAttribute('aria-valuenow'),'100');assert.equal((await style()).wave,'none');assert.equal((await style()).color,'rgb(29, 153, 103)');assert.equal(await page.locator('#dialogDownload').textContent(),'تثبيت التطبيق');
   await set('failed',50,100);assert.equal(await track.isVisible(),false);
   await set('running',35,100);await page.locator('#transferCancel').click();assert.equal(await page.evaluate(()=>window.cancelCount),1);assert.equal(await panel.isVisible(),false);
   assert.deepEqual(errors,[]);await page.close();
  }
  console.log('PASS BECHIR Wave with real UI: exact progress, unknown total, pause, ready, failure, native cancellation, reduced motion.');
 }finally{await browser.close();server.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
