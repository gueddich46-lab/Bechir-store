const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http'),path=require('node:path'),crypto=require('node:crypto');
const {chromium}=require('playwright');
const html=fs.readFileSync(path.join(__dirname,'app/src/main/assets/index.html'));
const phrases=JSON.parse(fs.readFileSync(path.join(__dirname,'scripts/am6_phrases.json'),'utf8')).phrases;
const normalize=t=>t.normalize('NFC').replace(/[\u064b-\u065f\u0670]/g,'').trim();
(async()=>{
 const server=http.createServer((req,res)=>{res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html)});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const url='http://127.0.0.1:'+server.address().port;
 const browser=await chromium.launch({headless:true});
 try{
  for(const viewport of [{width:320,height:568},{width:800,height:1100}]){
   const page=await browser.newPage({viewport,reducedMotion:'reduce'});const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>r.request().url().startsWith(url)?r.continue():r.abort());
   await page.addInitScript(()=>{
    window.fixture={state:'idle',bytes:0,total:-1,app:{kind:'available'}};
    window.spoken=[];window.stops=0;
    window.BechirVoice={say:t=>spoken.push(t),stop:()=>stops++};
    window.BechirDownloads={snapshot:()=>JSON.stringify({'1':fixture}),start:()=>JSON.stringify({status:fixture={state:'queued',bytes:0,total:100,app:{kind:'available'}}}),install:()=>JSON.stringify({status:fixture}),cancel:()=>JSON.stringify({status:fixture={state:'idle',bytes:0,total:100,app:{kind:'available'}}})};
   });
   await page.goto(url);await page.locator('#splash').waitFor({state:'hidden'});await page.locator('#bechirRobot[data-revealed="true"]').waitFor();
   assert.deepEqual(await page.evaluate(()=>spoken),[]);
   // Every actual UI utterance, after the exact production vocalizer, must map to its packed key.
   const marked=await page.evaluate(texts=>texts.map(t=>Bobo.vocalize(t)),phrases.map(p=>p.text));
   marked.forEach((t,i)=>assert.equal(normalize(t),normalize(phrases[i].text),'AM6 lookup mismatch: '+phrases[i].text));
   await page.locator('[data-tab="settings"]').click();
   const setting=page.locator('#settingsBoboVoice'),robot=page.locator('#bechirRobot'),bubble=page.locator('#robotBubble'),toggle=page.locator('#boboVoice');
   assert.ok(await setting.isVisible());assert.equal(await setting.getAttribute('aria-pressed'),'false');
   await setting.click();assert.equal(await setting.getAttribute('aria-pressed'),'true');assert.equal(await toggle.getAttribute('aria-pressed'),'true');
   await robot.click();await bubble.waitFor();assert.equal(await page.evaluate(()=>spoken.length),2,'distinct phrase must not be suppressed by previous greeting');
   let n=await page.evaluate(()=>stops);await page.locator('#robotDismiss').click();assert.ok(await page.evaluate(()=>stops)>n,'dismiss stops audio');
   await robot.click();await bubble.waitFor();assert.equal(await page.evaluate(()=>spoken.length),3,'repeat after dismiss is spoken again');
   await toggle.click();assert.equal(await setting.getAttribute('aria-pressed'),'false');assert.equal(await page.evaluate(()=>localStorage.getItem('bobo-voice')),'0');
   await page.locator('#robotDismiss').click();
   await setting.click();assert.equal(await setting.getAttribute('aria-pressed'),'true');
   await page.goto(url+'/#app-1');await page.locator('#splash').waitFor({state:'hidden'});await page.locator('#bechirRobot[data-revealed="true"]').waitFor();
   assert.equal(await page.evaluate(()=>localStorage.getItem('bobo-voice')),'1','preference persists');
   await page.evaluate(()=>{spoken.length=0});
   await robot.click();await bubble.waitFor();const go=page.locator('#robotGo');
   await go.click();await bubble.waitFor();await go.click();
   const set=(state,bytes,total)=>page.evaluate(args=>{fixture={...args,app:{kind:'available'}};refreshTransfers()}, {state,bytes,total});
   await set('running',100,100);
   let before=await page.evaluate(()=>spoken.length);
   // Fast completion must be announced exactly once, not suppressed or replaced by a second summary.
   await set('ready',100,100);
   let spoken=await page.evaluate(()=>window.spoken);assert.equal(spoken.length,before+1);assert.ok(normalize(spoken.at(-1)).includes('أصبح جاهزا للتثبيت'));
   n=await page.evaluate(()=>stops);await page.evaluate(()=>window.boboNativeVisibility(false));assert.ok(await page.evaluate(()=>stops)>n,'background stops voice');
   await page.evaluate(()=>window.boboNativeVisibility(true));
   assert.deepEqual(errors,[]);await page.close();
  }
  console.log('PASS voice settings synchronization, 43 exact packed keys, repeat after dismiss, no skipped rapid completion, one guided completion, background stop, phone/tablet');
 }finally{await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
