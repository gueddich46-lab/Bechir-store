const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const h=fs.readFileSync('bechir-mushaf-android/scripts/interactive-reader.html','utf8');
const source=h.match(/<script>([\s\S]*?)<\/script>/)[1];new vm.Script(source);
const fn=source.split('\n').filter(l=>/^function (hitVerse|pointForImage)\(/.test(l)).join('\n');
const context=vm.createContext({});vm.runInContext(fn,context);
const {hitVerse,pointForImage}=context;
const records=[[1,1,[[20,20,50,50]]],[1,2,[[40,40,80,80]]],[2,1,[[100,10,140,20],[100,30,140,40]]]];
assert.deepEqual(Array.from(hitVerse(records,25,25)),[1,1]);assert.equal(hitVerse(records,45,45),null);assert.equal(hitVerse(records,0,0),null);assert.equal(hitVerse(records,20,25),null);assert.deepEqual(Array.from(hitVerse(records,110,35)),[2,1]);
assert.deepEqual(Array.from(pointForImage({width:1000,height:1437,left:10,top:20},510,738.5)),[450,718.5]);
assert.equal(pointForImage({width:1000,height:1437,left:10,top:20},20,100),null);
const path='bechir-mushaf-android/app/src/main/assets/interactive-data.js';
if(fs.existsSync(path)){const c=vm.createContext({window:{}});vm.runInContext(fs.readFileSync(path,'utf8'),c);const pages=c.window.MUSHAF_DATA;assert.equal(pages.length,604);let count=0,detectable=0;
for(const p of pages){for(const [s,a,rects] of p){count++;let found=false;for(const [l,t,r,b] of rects){const hit=hitVerse(p,(l+r)/2,(t+b)/2);if(hit&&hit[0]===s&&hit[1]===a)found=true;}if(found)detectable++;}}
assert.equal(count,6236);console.log('Verse rectangles with unambiguous center:',detectable,'of',count);assert.equal(detectable,6236,'Every verse must have at least one unambiguous rectangle center');}
console.log('Reader syntax, overlapping/blank hit rejection and coordinate mapping passed.');
