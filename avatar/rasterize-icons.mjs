import fs from 'node:fs';
import {chromium} from 'playwright';
const html=fs.readFileSync('index.html','utf8');
const icons=[...new Set([...html.matchAll(/(?:["'])(icons\/[^"'\/]+\.svg|bechir-money\/icon\.svg)(?:["'])/g)].map(m=>m[1]))];
const browser=await chromium.launch({headless:true});
const page=await browser.newPage({colorScheme:'light'});
for(const src of icons){
 const raw=fs.readFileSync(src);
 const png=await page.evaluate(async svg=>{
  const img=new Image();img.src='data:image/svg+xml;base64,'+svg;await img.decode();
  const c=document.createElement('canvas');c.width=c.height=256;
  const x=c.getContext('2d');x.drawImage(img,0,0,256,256);
  return c.toDataURL('image/png').split(',')[1];
 },raw.toString('base64'));
 fs.writeFileSync(src.replace(/\.svg$/,'.original.png'),Buffer.from(png,'base64'));
}
await browser.close();
console.log('PASS original SVG colors rasterized without recoloring:',icons.length);
