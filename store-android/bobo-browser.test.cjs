const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http'),path=require('node:path');
const {chromium}=require('playwright');
(async()=>{
 const html=fs.readFileSync(path.join(__dirname,'app/src/main/assets/index.html'));
 const server=http.createServer((req,res)=>{res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html)});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const browser=await chromium.launch({headless:true,...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{})});
 try {
 for(const config of [{width:320,height:568},{width:360,height:780},{width:800,height:1100},{width:780,height:360},{width:1100,height:800}]){
  const page=await browser.newPage({viewport:config,userAgent:'Mozilla/5.0 BECHIR_STORE_ANDROID BECHIR_STORE_STARTUP',reducedMotion:config.width===800?'reduce':'no-preference'});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.request().url().startsWith('http://127.0.0.1:')?r.continue():r.abort());
  await page.addInitScript(()=>{window.fixture={state:'idle',bytes:0,total:-1,app:{kind:'available'}};window.calls=[];window.spoken=[];window.BechirVoice={say:t=>spoken.push(t),stop:()=>{}};window.BechirDownloads={snapshot:()=>JSON.stringify({'1':fixture}),start:()=>JSON.stringify({status:fixture={state:'queued',bytes:0,total:100,app:{kind:'available'}}}),install:()=>JSON.stringify({status:fixture}),cancel:()=>JSON.stringify({status:fixture={state:'idle',bytes:0,total:100,app:{kind:'available'}}})}});
  await page.goto('http://127.0.0.1:'+server.address().port);const intro=page.locator('#splash'),dock=page.locator('#robotDock'),robot=page.locator('#bechirRobot'),stage=page.locator('#boboStage');
  assert.ok(await intro.isVisible());assert.equal(await intro.locator('#boboIntroName').textContent(),'BO-BO');const introLabel=await intro.locator('#boboIntroName').boundingBox();const introArt=await intro.locator('.intro-robot').boundingBox();assert.ok(introLabel.y>=introArt.y+introArt.height-1,'intro name below art');assert.ok(Math.abs(introLabel.x+introLabel.width/2-introArt.x-introArt.width/2)<2,'centered intro label');assert.equal(await intro.locator('.eyeUnit').count(),2);assert.equal(await stage.locator('.eyeUnit').count(),2);assert.equal(await robot.getAttribute('data-revealed'),null);
  await page.evaluate(()=>window.bechirBeginEntrance());await intro.waitFor({state:'hidden'});await page.locator('#bechirRobot[data-revealed="true"]').waitFor({state:'visible'});
  assert.equal(await dock.getAttribute('data-bobo'),'true');await page.waitForTimeout(260);assert.equal(await dock.locator('.logo').evaluate(e=>getComputedStyle(e).opacity),'0');assert.equal(await dock.locator('#boboName').textContent(),'BO-BO');assert.equal(await dock.locator('#boboName').evaluate(e=>getComputedStyle(e).opacity),'1');assert.equal(await stage.getAttribute('data-bobo-mode'),'wave');
  await page.waitForTimeout(250);const bounds=await robot.boundingBox();assert.ok(bounds.x>=0&&bounds.y>=0&&bounds.x+bounds.width<=config.width+1); const expected=config.width<350?64:config.width>=700&&config.height>=550?88:72;assert.equal(bounds.width,expected);const anchor=await dock.boundingBox();assert.equal(anchor.width,expected);const caption=await dock.locator('#boboName').boundingBox();assert.ok(caption.y>=bounds.y+bounds.height-2,'header name below robot');assert.ok(Math.abs(caption.x+caption.width/2-bounds.x-bounds.width/2)<3,'centered header label');const search=await page.locator('#search').boundingBox();assert.ok(bounds.x+bounds.width<=search.x+1,'enlarged BO-BO must not cover search');assert.ok(search.width>=40,'usable search input');
  assert.deepEqual(await page.evaluate(()=>spoken),[]);await robot.click();await page.locator('#robotBubble').waitFor();assert.equal(await page.locator('#boboMoves option').count(),32);
  await page.locator('#boboMoves').selectOption('laugh');assert.equal(await stage.getAttribute('data-bobo-mode'),'laugh');assert.equal(await stage.locator('.eyeUnit').count(),2);assert.equal(await stage.locator('.eLaugh.hide').count(),1);
  await page.locator('#boboVoice').click();assert.equal(await page.locator('#boboVoice').getAttribute('aria-pressed'),'true');assert.ok((await page.evaluate(()=>spoken))[0].includes('بُوبُو'));await page.locator('#boboVoice').click();
  await page.locator('#robotDismiss').click();await page.locator('#search').fill('BECHIR');await page.waitForTimeout(300);assert.equal(await stage.getAttribute('data-bobo-mode'),'search');
  const set=async(state,bytes,total,kind='available')=>page.evaluate(args=>{window.fixture={state:args.state,bytes:args.bytes,total:args.total,app:{kind:args.kind}};refreshTransfers()}, {state,bytes,total,kind});
  await set('running',100,100);assert.equal(await stage.getAttribute('data-bobo-mode'),'work');await set('ready',100,100);assert.equal(await stage.getAttribute('data-bobo-mode'),'party');await set('running',10,100);await set('failed',10,100);assert.equal(await stage.getAttribute('data-bobo-mode'),'sad');
  assert.deepEqual(errors,[]);await page.close();
 }
 console.log('PASS purple BO-BO: native handoff, same header slot, 31 expressions and movements, unified eyes, opt-in Arabic voice, real state transitions, phone/tablet orientation.');
 }finally{await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
