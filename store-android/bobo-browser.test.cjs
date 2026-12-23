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
  await page.addInitScript(()=>{window.entryAnimations=[];document.addEventListener('animationstart',e=>{if(e.target.id==='boboStage'&&e.animationName==='boboEntryReveal')window.entryAnimations.push(e.animationName)});window.fixture={state:'idle',bytes:0,total:-1,app:{kind:'available'}};window.calls=[];window.spoken=[];window.BechirVoice={say:t=>spoken.push(t),stop:()=>{}};window.BechirDownloads={snapshot:()=>JSON.stringify({'1':fixture}),start:()=>JSON.stringify({status:fixture={state:'queued',bytes:0,total:100,app:{kind:'available'}}}),install:()=>JSON.stringify({status:fixture}),cancel:()=>JSON.stringify({status:fixture={state:'idle',bytes:0,total:100,app:{kind:'available'}}})}});
  await page.goto('http://127.0.0.1:'+server.address().port);const intro=page.locator('#splash'),dock=page.locator('#robotDock'),robot=page.locator('#bechirRobot'),stage=page.locator('#boboStage');
  assert.ok(await intro.isVisible());assert.equal(await intro.locator('#boboIntro canvas').count(),1);assert.equal(await stage.locator('canvas').count(),1);assert.equal(await robot.getAttribute('data-revealed'),null);
  const fallback=page.locator('.intro-eyes-open');const prepared=await page.evaluate(()=>window.bechirPrepareEntrance());assert.equal(prepared,true,'native handoff waits for real pixels');
  const painted=await page.locator('#boboIntro').evaluate(e=>{const c=e.firstChild,d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;return {ready:e.dataset.frameReady,visible:d.some((v,i)=>i%4===3&&v>0),fallbackVisible:getComputedStyle(e.previousElementSibling).visibility!=='hidden'}});
  assert.ok((painted.ready==='true'&&painted.visible)||painted.fallbackVisible,'no empty startup frame');
  if(painted.ready==='true')assert.equal(painted.fallbackVisible,false,'static artwork hidden only after canvas paint');
  await page.evaluate(()=>window.bechirBeginEntrance());await intro.waitFor({state:'hidden'});if(config.width!==800){assert.equal(await robot.getAttribute('data-revealed'),null,'B appears before BO-BO');assert.equal(await dock.locator('.logo').evaluate(e=>getComputedStyle(e).opacity),'1')};await page.locator('#bechirRobot[data-revealed="true"]').waitFor({state:'visible'});
  assert.equal(await dock.getAttribute('data-bobo'),'true');await page.waitForTimeout(260);assert.equal(await dock.locator('.logo').evaluate(e=>getComputedStyle(e).opacity),'0');assert.equal(await dock.locator('#boboName').count(),0);assert.equal(await stage.getAttribute('data-bobo-mode'),'wave');
  await page.waitForTimeout(250);assert.equal(await stage.evaluate(e=>e.classList.contains('bobo-reveal')),false,'entry transition completes');assert.deepEqual(await page.evaluate(()=>window.entryAnimations),config.width===800?[]:['boboEntryReveal'],'exactly one entrance effect respects reduced motion');const bounds=await robot.boundingBox();assert.ok(bounds.x>=0&&bounds.y>=0&&bounds.x+bounds.width<=config.width+1); const expected=config.width<350?64:config.width>=700&&config.height>=550?88:72;assert.equal(bounds.width,expected);const anchor=await dock.boundingBox();assert.equal(anchor.width,expected);const search=await page.locator('#search').boundingBox();assert.ok(bounds.x+bounds.width<=search.x+1,'enlarged BO-BO must not cover search');assert.ok(search.width>=40,'usable search input');assert.equal(await page.locator('#homeHeader').evaluate(e=>getComputedStyle(e).borderBottomWidth),'0px');const canvas=stage.locator('canvas');assert.equal(await canvas.evaluate(e=>getComputedStyle(e).pointerEvents),'none');assert.ok(await canvas.evaluate(e=>e.width>0&&e.height>0));const sizing=await stage.evaluate(e=>({w:e.clientWidth,h:e.clientHeight,s:Number(e.dataset.renderScale),canvasH:e.firstChild.getBoundingClientRect().height}));assert.ok(Math.abs(sizing.s/Math.min(sizing.w/755,sizing.h/980)-1.10)<.001,'robot drawing 10% larger inside unchanged dock');assert.ok(sizing.canvasH>=sizing.h+26,'flight drawing has room above/below without growing header');
  assert.deepEqual(await page.evaluate(()=>spoken),[]);await robot.click();await page.locator('#robotBubble').waitFor();assert.equal(await page.locator('#boboMoves option').count(),35);
  const origin=await stage.boundingBox();await page.locator('#boboMoves').selectOption('fly');await page.waitForTimeout(550);const power=Number(await stage.getAttribute('data-power'));const lean=Number(await stage.getAttribute('data-lean'));const during=await stage.boundingBox();
  if(config.width===800){assert.ok(power<=.45&&Math.abs(lean)<.01);assert.ok(Math.abs(during.x-origin.x)<2)}else{assert.ok(power>.6&&lean>.05,'source jet boosts and leans');assert.ok(during.x>origin.x+15,'actual horizontal travel');await page.waitForTimeout(650);assert.equal(await stage.getAttribute('data-direction'),'-1');}
  await page.waitForTimeout(1800);assert.ok(Number(await stage.getAttribute('data-power'))<=.45,'returns to calm jet');assert.ok(Math.abs((await stage.boundingBox()).x-origin.x)<2);
  // Every source expression remains selectable and renders, including new happy and spin.
  for(const m of ['idle','wave','work','sleep','smile','laugh','happy','sad','wow','think','jump','spin','dance','love','angry','party','yes','no','ok','error','load','search','read','music','eat','charge','alert']){
   await page.locator('#boboMoves').selectOption(m);if(m==='work'||m==='load')await page.evaluate(()=>refreshTransfers());assert.equal(await stage.getAttribute('data-bobo-mode'),m);
  }
  await page.locator('#boboMoves').selectOption('laugh');
  await page.waitForTimeout(100);
  assert.ok(await canvas.evaluate(e=>{const d=e.getContext('2d').getImageData(0,0,e.width,e.height).data;return d.some((v,i)=>i%4===3&&v>0)}),'real rendered pixels');
  if(config.width===360){for(const m of ['walk','hop','roll','teleport','tour']){await page.locator('#boboMoves').selectOption(m);assert.equal(await stage.getAttribute('data-flight'),m);await page.waitForTimeout(150)}
   await page.locator('#robotDismiss').click();assert.equal(await stage.getAttribute('data-flight'),'');await robot.click();await page.locator('#robotBubble').waitFor();
  }
  await page.locator('#boboVoice').click();assert.equal(await page.locator('#boboVoice').getAttribute('aria-pressed'),'true');assert.ok((await page.evaluate(()=>spoken))[0].includes('بُوبُو'));await page.locator('#boboVoice').click();
  await page.locator('#robotDismiss').click();
  if(config.width===360){
   const a=page.locator('.app-open').first();await a.scrollIntoViewIfNeeded();const before=await robot.boundingBox();
   await a.click();await page.locator('#bechirRobot[data-nav-flight=true]').waitFor({state:'attached'});
   await page.waitForTimeout(130);const mid=await robot.boundingBox();assert.ok(Math.hypot(mid.x-before.x,mid.y-before.y)>8,'real store navigation moves the robot');
   assert.equal(await robot.evaluate(e=>getComputedStyle(e).pointerEvents),'none','moving character does not intercept store taps');
   await page.locator('#robotBubble').waitFor({state:'visible'});assert.equal(await robot.getAttribute('data-nav-flight'),null,'guide opens only after arrival');
   await page.locator('#robotReturn').click();await page.locator('#homeHeader').waitFor();await page.waitForTimeout(1000);
   assert.equal(await robot.getAttribute('data-nav-flight'),null);
  }
  await page.locator('#search').fill('BECHIR');await page.waitForTimeout(300);assert.equal(await stage.getAttribute('data-bobo-mode'),'search');
  const set=async(state,bytes,total,kind='available')=>page.evaluate(args=>{window.fixture={state:args.state,bytes:args.bytes,total:args.total,app:{kind:args.kind}};refreshTransfers()}, {state,bytes,total,kind});
  await set('running',100,100);assert.equal(await stage.getAttribute('data-bobo-mode'),'work');await set('ready',100,100);assert.equal(await stage.getAttribute('data-bobo-mode'),'party');await set('running',10,100);await set('failed',10,100);assert.equal(await stage.getAttribute('data-bobo-mode'),'sad');
  assert.deepEqual(errors,[]);await page.close();
 }
 console.log('PASS flying BO-BO: original canvas art, 34 expressions/movements, real horizontal travel and direction reversal, reduced-motion, no touch capture, state/voice regression, phone/tablet sizes.');
 }finally{await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
