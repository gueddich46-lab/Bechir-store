const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http'),path=require('node:path');
const {chromium}=require('playwright');
(async()=>{
 const html=fs.readFileSync(path.join(__dirname,'app/src/main/assets/index.html'));
 const server=http.createServer((req,res)=>{res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html)});
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({headless:true});
 try{
  for(const width of [360,800]){
   const page=await browser.newPage({viewport:{width,height:width===360?780:1100},isMobile:width===360,hasTouch:true,reducedMotion:'reduce'});
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
   await page.addInitScript(()=>{
    window.fixture={state:'idle',bytes:0,total:-1,app:{kind:'available'}};
    window.calls=[];
    const change=(method,state)=>{window.calls.push(method);if(state)window.fixture={state,bytes:0,total:100,app:{kind:'available'}};return JSON.stringify({status:window.fixture})};
    window.BechirDownloads={snapshot:()=>JSON.stringify({'1':window.fixture}),start:()=>change('start','queued'),install:()=>change('install'),cancel:()=>change('cancel','idle')};
   });
   await page.goto('http://127.0.0.1:'+server.address().port+'/#app-1');
   const robot=page.locator('#bechirRobot'),bubble=page.locator('#robotBubble'),msg=page.locator('#robotMessage'),go=page.locator('#robotGo'),btn=page.locator('#dialogDownload');
   await robot.click();await bubble.waitFor();
   assert.equal(await bubble.getAttribute('data-inline'),'true');
   const clearTitle=await page.evaluate(()=>{let b=document.querySelector('#robotBubble').getBoundingClientRect(),t=document.querySelector('#dialogName').getBoundingClientRect();return b.bottom<=t.top;});
   assert.ok(clearTitle,'bubble does not cover title');assert.deepEqual(await page.evaluate(()=>window.calls),[]);
   await go.click();await bubble.waitFor();assert.equal(await go.textContent(),'تنزيل التطبيق');await go.click();
   assert.deepEqual(await page.evaluate(()=>window.calls),['start']);
   assert.ok((await msg.textContent()).includes('الانتظار'));
   const set=async(state,bytes,total)=>page.evaluate(({state,bytes,total})=>{window.fixture={state,bytes,total,app:{kind:'available'}};refreshTransfers()},{state,bytes,total});
   await set('running',100,100);
   assert.ok((await msg.textContent()).includes('جارٍ'));assert.ok(!(await robot.getAttribute('class')||'').includes('jump'));
   await set('failed',100,100);assert.ok((await msg.textContent()).includes('تعذر'));
   await go.click();assert.deepEqual(await page.evaluate(()=>window.calls),['start','start']);
   await set('paused',40,100);assert.ok((await msg.textContent()).includes('مؤقتًا'));
   await set('unknown',40,100);assert.ok((await msg.textContent()).includes('أنتظر'));
   await set('ready',100,100);assert.ok((await msg.textContent()).includes('جاهزًا للتثبيت'));
   assert.equal(await btn.textContent(),'تثبيت التطبيق');assert.deepEqual(await page.evaluate(()=>window.calls),['start','start']);
   const clearDownload=await page.evaluate(()=>{let b=document.querySelector('#robotBubble').getBoundingClientRect(),t=document.querySelector('#dialogDownload').getBoundingClientRect();return b.bottom<=t.top;});
   assert.ok(clearDownload,'inline bubble does not cover install action');
   await go.click();assert.deepEqual(await page.evaluate(()=>window.calls),['start','start','install']);
   await page.locator('#robotReturn').click();await page.locator('#homeHeader').waitFor();
   assert.deepEqual(errors,[]);await page.close();
  }
  console.log('PASS robot browser: native transfer mock, 100% running not success, failed, retry, paused, unknown, ready, explicit install, unobstructed details, phone/tablet.');
 }finally{await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
