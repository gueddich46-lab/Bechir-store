import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const browser=await chromium.launch({headless:true,args:['--autoplay-policy=user-gesture-required']});
for(const viewport of [{width:360,height:800},{width:800,height:1100}]){
 const page=await browser.newPage({viewport});
 await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:8080/')?route.continue():route.abort());
 await page.addInitScript(()=>{
  window.greetings=0;window.attempts=0;
  HTMLMediaElement.prototype.play=function(){window.attempts++;if(window.attempts===1)return Promise.reject(new Error('autoplay blocked'));window.greetings++;return Promise.resolve()};
 });
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:8080/');
 const avatar=page.locator('#storeAvatar');
 await avatar.waitFor({state:'visible'});
 assert.equal(await page.locator('.app').count(),14);
 assert.equal(await page.evaluate(()=>getComputedStyle(document.documentElement).colorScheme),'dark');
 const localIcons=await page.locator('.app-icon').evaluateAll(imgs=>imgs.filter(i=>i.getAttribute('src').endsWith('.original.png')).map(i=>i.getAttribute('src')));
 assert.equal(localIcons.length,11);
 for(const path of localIcons){assert.ok((await page.request.get('http://127.0.0.1:8080/'+path)).ok(),path)}
 const sound=await page.request.get('http://127.0.0.1:8080/audio/store-welcome.wav');assert.ok(sound.ok());assert.equal((await sound.body()).length,107052);
 assert.equal(await page.locator('.hero-brand-logo').isVisible(),false);
 const frame=avatar.locator('.store-avatar-frame');
 await page.waitForTimeout(1900);
 await avatar.click();
 await page.waitForTimeout(350);
 assert.notEqual(await frame.evaluate(el=>el.style.backgroundPosition),'0% 0%');
 await page.waitForTimeout(1700);
 await avatar.click();await page.waitForTimeout(1900);
 assert.equal(await page.evaluate(()=>window.greetings),1);
 assert.equal(await frame.evaluate(el=>el.style.backgroundPosition),'0% 0%');
 assert.deepEqual(errors,[]);
 await page.screenshot({path:'review/store-'+viewport.width+'.png'});
 await page.close();
}
await browser.close();
console.log('PASS: avatar loaded, one jump on entry, tap replay, autoplay fallback once, 14 apps unchanged, mobile and tablet');
