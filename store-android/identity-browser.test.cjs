const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),http=require('node:http');
const {chromium}=require('playwright');
(async()=>{
 const html=fs.readFileSync(path.join(__dirname,'app/src/main/assets/index.html'));
 const server=http.createServer((req,res)=>{res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html)});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const browser=await chromium.launch({headless:true,...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{})});
 try{
   for(const config of [{width:360,height:780,motion:'no-preference'},{width:800,height:1100,motion:'no-preference'},{width:360,height:780,motion:'reduce'},{width:360,height:780,motion:'no-preference',native:true},{width:800,height:1100,motion:'reduce',native:true}]){
     const page=await browser.newPage({viewport:{width:config.width,height:config.height},reducedMotion:config.motion,...(config.native?{userAgent:'Mozilla/5.0 BECHIR_STORE_ANDROID BECHIR_STORE_STARTUP'}:{})});
     const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.route('**/*',r=>r.request().url().startsWith('http://127.0.0.1:')?r.continue():r.abort());
     await page.addInitScript(()=>{window.seen=[];document.addEventListener('animationstart',e=>{if(e.target.closest('#splash'))window.seen.push(e.animationName)});});
     await page.goto('http://127.0.0.1:'+server.address().port,{waitUntil:'domcontentloaded'});
     const result=await page.evaluate(()=>{const s=document.getElementById('splash'),i=s.querySelector('.intro-robot'),r=i.getBoundingClientRect();return {onlyRobot:s.children.length===1&&s.querySelectorAll('img').length===2,src:s.querySelector('.intro-eyes-open').src===ASSETS.robot,blink:s.querySelector('.intro-eyes-blink').src===ASSETS.blink,bounds:r.width>0&&r.left>=0&&r.right<=innerWidth,animations:getComputedStyle(i).animationName};});
     assert.ok(result.onlyRobot&&result.src&&result.blink);
     if(config.native){await page.waitForTimeout(1300);assert.ok(await page.locator('#splash').isVisible(),'native handoff must hold the intro');assert.equal(await page.evaluate(()=>document.documentElement.classList.contains('native-entrance-pending')),true);await page.evaluate(()=>{window.bechirBeginEntrance();window.bechirBeginEntrance()});assert.equal(await page.evaluate(()=>document.documentElement.classList.contains('native-entrance-pending')),false);}
     if(config.motion==='no-preference'){assert.equal(result.animations,'storeIntroHop');assert.ok(result.bounds);await page.waitForFunction(()=>window.seen.includes('storeIntroHop'));await page.waitForFunction(()=>window.seen.includes('storeIntroBlink'))}else assert.equal(result.animations,'none');
     await page.locator('#splash').waitFor({state:'hidden',timeout:3000});
     assert.ok(await page.locator('#bechirRobot').isVisible());
     assert.ok(await page.evaluate(()=>document.querySelector('#robotDock .logo').src===ASSETS.b));
     await page.locator('#bechirRobot').click();assert.ok(await page.locator('#robotBubble').isVisible());
     assert.deepEqual(errors,[]);await page.close();
   }
   console.log('PASS identity entrance: exact existing robot + blink, one jump, phone/tablet, reduced motion, native handoff waits for page, home robot and B preserved.');
 }finally{await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
