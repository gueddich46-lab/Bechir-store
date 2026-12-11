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
 assert.equal(await page.locator('.hero-brand-logo').isVisible(),false);
 const frame=avatar.locator('.store-avatar-frame');
 await page.waitForTimeout(1300);
 await avatar.click();
 await page.waitForTimeout(350);
 assert.notEqual(await frame.evaluate(el=>el.style.backgroundPosition),'0% 0%');
 await page.waitForTimeout(1100);
 await avatar.click();await page.waitForTimeout(1300);
 assert.equal(await page.evaluate(()=>window.greetings),1);
 assert.equal(await frame.evaluate(el=>el.style.backgroundPosition),'0% 0%');
 assert.deepEqual(errors,[]);
 await page.screenshot({path:'review/store-'+viewport.width+'.png'});
 await page.close();
}
await browser.close();
console.log('PASS: avatar loaded, one jump on entry, tap replay, autoplay fallback once, 14 apps unchanged, mobile and tablet');
