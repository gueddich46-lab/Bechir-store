const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http'),path=require('node:path');
const {chromium}=require('playwright');
(async()=>{
 const html=fs.readFileSync(path.join(__dirname,'app/src/main/assets/index.html')),server=http.createServer((req,res)=>{res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html)});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const url='http://127.0.0.1:'+server.address().port,browser=await chromium.launch({headless:true});
 try{
  for(const variant of [{native:'dark',old:'light',startup:'dark',want:'dark'},{native:'light',old:'dark',startup:'light',want:'light'},{native:'',old:'dark',startup:'light',want:'dark'},{native:'',old:null,startup:'dark',want:'dark'}]){
   const p=await browser.newPage({viewport:{width:360,height:780},userAgent:'BECHIR_STORE_ANDROID BECHIR_STORE_STARTUP',reducedMotion:'reduce'});
   await p.route('**/*',r=>r.request().url().startsWith(url)?r.continue():r.abort());
   await p.addInitScript(v=>{
    if(v.old!==null)localStorage.setItem('bechir-store-theme',v.old);else localStorage.removeItem('bechir-store-theme');
    window.nativeTheme=v.native;window.themeCalls=[];window.BechirTheme={getTheme:()=>nativeTheme,getStartupTheme:()=>v.startup,setTheme:t=>{themeCalls.push({theme:t,body:!!document.body});nativeTheme=t}};
   },variant);
   await p.goto(url);
   assert.equal(await p.locator('html').getAttribute('data-theme'),variant.want);
   assert.deepEqual((await p.evaluate(()=>themeCalls))[0],{theme:variant.want,body:false},'theme sync occurs before body and splash');
   assert.equal(await p.locator('meta[name=theme-color]').getAttribute('content'),variant.want==='dark'?'#101526':'#ffffff');
   assert.equal(await p.locator('#splash').evaluate(e=>getComputedStyle(e).backgroundImage.includes('rgb(59, 40, 92)')),variant.want==='dark');
   assert.ok(await p.locator('#splash').isVisible());
   await p.evaluate(()=>window.bechirBeginEntrance());await p.locator('#splash').waitFor({state:'hidden'});
   await p.locator('#theme').click();const toggled=variant.want==='dark'?'light':'dark';
   assert.equal(await p.locator('html').getAttribute('data-theme'),toggled);
   assert.equal(await p.evaluate(()=>nativeTheme),toggled);
   assert.equal(await p.evaluate(()=>localStorage.getItem('bechir-store-theme')),toggled);
   await p.close();
  }
  console.log('PASS theme: native dark/light on first render, migration from old web theme, first-launch system fallback, matching splash and immediate persistent toggle');
 }finally{await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
