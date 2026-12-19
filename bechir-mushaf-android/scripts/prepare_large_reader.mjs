import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const [upstream, independentFile, output]=process.argv.slice(2);
const pinned='18efc6e299a54d3ac36ec293f09dab634b3a4719';
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const edition=read(path.join(upstream,'editions/hafs-quran-text.json'));
const independent=read(independentFile);
const corpus=read(path.join(upstream,'packages/rules/rules.json'));
const scheme=read(path.join(upstream,'packages/schemes/dar-al-maarifa.json'));
const {Tajweed,toHtml}=await import(pathToFileURL(path.resolve(upstream,'packages/core/dist/index.js')));
assert.equal(edition.riwayah,'hafs-an-asim');
assert.equal(corpus.riwayah,'hafs-an-asim');
assert.equal(independent.counting.ayah_count,6236);
assert.equal(edition.source.kfgqpc.sha256,'cdec7341b7c684e7b8dd469c4b68988914d2784e924c7e6cbb9cb4b57c24f013');
assert.equal(independent.provenance.text.sha256,edition.source.kfgqpc.sha256);
const refs=independent.surahs.flatMap(s=>Array.from({length:s.ayah_count},(_,i)=>s.number+':'+(i+1)));
assert.equal(refs.length,6236);
assert.equal(independent.ayah_starts.length,refs.length);
assert.deepEqual(Object.keys(edition.ayahs),refs);
const marks=new Map();
for(const [word,type] of independent.marks||[]){if(!marks.has(word))marks.set(word,[]);marks.get(word).push(type);}
const skip=new Set(corpus.rules.filter(r=>r.status!=='stable'||r.needsReview||(r.disputed&&!r.disputed.resolved_by)).map(r=>r.id));
const engine=new Tajweed(corpus);
const verses=Object.create(null);
let colored=0, excluded=0;
for(let i=0;i<refs.length;i++){
 const key=refs[i],text=edition.ayahs[key];
 const words=[];
 for(let pos=independent.ayah_starts[i];pos<(independent.ayah_starts[i+1]??independent.words.length);pos++){
   let word=independent.words[pos];
   for(const k of marks.get(pos)||[]){const m=independent.mark_types[k];assert.ok(m.sign);word=m.side==='before'?m.sign+' '+word:word+m.sign;}
   words.push(word);
 }
 assert.equal(text,words.join(' '),'Quran text mismatch '+key);
 assert.ok(text.length>0&&!/[<>\u200d]/u.test(text),'Unexpected source markup or joiner '+key);
 const all=engine.analyze(text);
 const spans=all.filter(s=>!skip.has(s.ruleId));
 excluded+=all.length-spans.length;
 const html=toHtml(text,spans,corpus,{scheme});
 // Only known span markup, no script/event tags; exact original text after removing renderer joiners.
 assert.ok(!/<(?!\/?span(?:\s|>))/i.test(html),'Unexpected HTML '+key);
 assert.ok(!/\son[a-z]+\s*=/i.test(html),'Unexpected event attribute '+key);
 const plain=html.replace(/<[^>]*>/g,'').replace(/\u200d/g,'').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&#39;/g,"'");
 assert.equal(plain,text,'Rendered text changed '+key);
 if(html.includes('class="tajweed'))colored++;
 verses[key]=[text,html];
}
assert.equal(Object.keys(verses).length,6236);
assert.ok(colored>5000,'Unexpectedly sparse colors');
const legend=scheme.classes.map(c=>{assert.match(c.color,/^#[0-9a-fA-F]{6}$/);return[c.label.ar,c.color]});
fs.writeFileSync(output,'window.MUSHAF_LARGE='+JSON.stringify({verses,legend,source:pinned})+';');
console.log('Verified 6236 source ayahs against separate KFGQPC-derived dataset and round-tripped rendered text. Colored ayahs:',colored,'; omitted uncertain rule spans:',excluded);
