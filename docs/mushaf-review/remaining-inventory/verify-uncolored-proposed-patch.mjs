/**
 * REVIEW ONLY. No production source, original Quran text, or release modified.
 * Usage: node --experimental-transform-types verify-uncolored-proposed-patch.mjs ENGINE_DIR EDITION_JSON PRIOR_261_JSON INVENTORY_JSON FULL_VISUAL_JSON
 * All inputs are pinned review artifacts. PRIOR_261_JSON is the combined array of existing exact-span observations.
 */
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const [root,editionFile,priorFile,inventoryFile,visualFile]=process.argv.slice(2);
assert(visualFile);
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const corpus=read(path.join(root,'packages/rules/rules.json'));
const scheme=read(path.join(root,'packages/schemes/dar-al-maarifa.json'));
const edition=read(editionFile);
const prior=read(priorFile);
const inventory=read(inventoryFile);
const visual=read(visualFile);
const {Tajweed,toHtml}=await import(pathToFileURL(path.resolve(root,'packages/core/src/index.ts')).href);
assert.equal(visual.reviewApproved,false);
assert.equal(visual.rows.length,66);
assert.equal(visual.remainingUnobservedSpans,0);
assert.equal(prior.length,261);
assert.equal(inventory.rows.length,66);
assert.equal(corpus.version,'0.5.0');
const key=(ref,s)=>[ref,s.ruleId,s.start,s.end,s.focusStart,s.focusEnd].join('|');
const priorKeys=new Set(prior.map(o=>key(o.ref,o.span)));
assert.equal(priorKeys.size,261);
const pending=new Map();
const expected=new Map();
const held=new Map();
const aliases=new Map();
const trialCorpus=structuredClone(corpus),trialScheme=structuredClone(scheme);
const hukumId='review-mutajanisain-idgham-kamil';
trialCorpus.hukums.push({id:hukumId,category:'mutajanisain-sagheer',label:{ar:'مقترح للمراجعة: إدغام المتجانسين الصغير الكامل'}});
for(const old of corpus.rules.filter(r=>/^mutamathilain-idgham-kamil\.(32|33|34|35|36|37)$/.test(r.id))){
  const ruleId=hukumId+'.'+old.id.split('.').at(-1);
  aliases.set(old.id,ruleId);
  trialCorpus.rules.push({...old,id:ruleId,hukum:hukumId,status:'disputed',needsReview:true,label:{ar:'مقترح غير معتمد: '+old.label.ar}});
}
assert.equal(aliases.size,6);
const gray=trialScheme.classes.find(c=>c.id==='idgham-mutajanisain');
gray.rules.push(...aliases.values());
for(let j=0;j<inventory.rows.length;j++){
  const i=inventory.rows[j],v=visual.rows[j];
  assert.equal(i.ref,v.ref);assert.equal(i.rule,v.rule);assert.deepEqual(i.candidate,v.candidate);
  const [start,end,focusStart,focusEnd]=i.span;
  const k=key(i.ref,{ruleId:i.rule,start,end,focusStart,focusEnd});
  const selected=v.group==='different-letter-idgham-pattern'||(v.group==='opening-letter-madd'&&i.candidate[0][1]!=='ع');
  assert(!pending.has(k)&&!held.has(k));
  if(!selected){held.set(k,{ref:i.ref,rule:i.rule,reason:v.disposition,targets:i.candidate});continue;}
  assert.equal(v.visual.observedFamily,aliases.has(i.rule)?'gray':'red');
  const ruleId=aliases.get(i.rule)||i.rule;
  pending.set(k,{ruleId,ref:i.ref});
  for(const [offset,char,color] of i.candidate){
    const t=i.ref+'|'+offset;assert(!expected.has(t));
    expected.set(t,{ref:i.ref,offset,char,color,ruleId});
  }
}
assert.equal(pending.size,62);assert.equal(expected.size,66);assert.equal(held.size,4);
const open=corpus.rules.filter(r=>r.disputed&&!r.disputed.resolved_by);
assert.equal(open.length,11);
const refs=new Map(open.map(r=>[r.id,new Set(r.disputed.occurrences)]));
const decode=s=>s.replace(/&(?:amp|lt|gt|quot);/g,x=>({'&amp;':'&','&lt;':'<','&gt;':'>','&quot;':'"'}[x]));
function trace(html,plain){
  const chars=[],attrs=[];let attr=null;
  for(const t of html.split(/(<[^>]+>)/u)){
    if(!t)continue;
    if(t.startsWith('<span ')){assert.equal(attr,null);attr={color:t.match(/style="color:(#[0-9a-f]{6})"/i)?.[1].toLowerCase(),id:t.match(/data-rule="([^"]+)"/)?.[1]};assert(attr.color&&attr.id);}
    else if(t==='</span>'){assert(attr);attr=null;}
    else{assert(!t.startsWith('<'));for(const c of decode(t)){if(c==='\u200d')continue;chars.push(c);attrs.push(attr)}}
  }
  assert.equal(attr,null);assert.equal(chars.join(''),plain);
  return {chars,attrs};
}
const engine=new Tajweed(corpus),seen=new Set(),seenPrior=new Set(),seenHeld=new Set(),seenSpans=new Set(),affected=new Set();
const counts={verses:0,affectedVerses:0,addedGray:0,addedRed:0,changedExisting:0,removed:0,unchanged:0};
for(const [ref,plain] of Object.entries(edition.ayahs)){
  const all=engine.analyze(plain);
  const baseline=all.filter(s=>{
    const k=key(ref,s);
    if(priorKeys.has(k)){seenPrior.add(k);return true;}
    return !refs.has(s.ruleId)||(!s.ruleId.startsWith('mutamathilain-idgham-kamil.')&&!refs.get(s.ruleId).has(ref))
  });
  const additions=[];
  for(const s of all){
    const k=key(ref,s);
    if(held.has(k)){assert(!baseline.includes(s));seenHeld.add(k);}
    if(!pending.has(k))continue;
    assert(!baseline.includes(s));seenSpans.add(k);
    const n=pending.get(k);
    additions.push(aliases.has(s.ruleId)?{...s,ruleId:n.ruleId,hukumId,categoryId:'mutajanisain-sagheer',topicId:'letter-relations'}:s);
  }
  const a=trace(toHtml(plain,baseline,corpus,{scheme}),plain);
  const b=trace(toHtml(plain,[...baseline,...additions],trialCorpus,{scheme:trialScheme}),plain);
  assert.deepEqual(a.chars,b.chars);
  for(let offset=0;offset<a.chars.length;offset++){
    const one=a.attrs[offset],two=b.attrs[offset],k=ref+'|'+offset,t=expected.get(k);
    if(!t){assert.deepEqual(two,one,'Unexpected attribute change '+k);counts.unchanged++;continue;}
    assert.equal(one,null);assert.equal(two?.color,t.color);assert.equal(two?.id,t.ruleId);assert.equal(a.chars[offset],t.char);
    seen.add(k);affected.add(ref);
    counts[t.color==='#a5a3a4'?'addedGray':'addedRed']++;
  }
  counts.verses++;
}
counts.affectedVerses=affected.size;
assert.equal(counts.verses,6236);assert.equal(seenPrior.size,261);assert.equal(seenHeld.size,4);
assert.equal(seenSpans.size,62);assert.equal(seen.size,66);
assert.equal(counts.addedGray,58);assert.equal(counts.addedRed,8);
console.log(JSON.stringify({reviewApproved:false,publicationApproved:false,stage:'isolated-render-trial',engineRevision:visual.engineRevision,sourceVisualCommit:'7b6b281116fe7e2808d29a9a2c7508a9449ad8c6',editionSha256:createHash('sha256').update(fs.readFileSync(editionFile)).digest('hex'),priorObservationsPreserved:seenPrior.size,selectedSpans:seenSpans.size,counts,heldSpans:[...held.values()],proposedAliases:Object.fromEntries(aliases),proposedTargets:[...expected.values()],limitations:['No rule corpus or app changed. Aliases are in-memory proposals; need qualified review before integration.','Text and HTML per-codepoint color and rule attributes tested; device glyph layout not tested here.','Both ayn spans remain uncolored to avoid asserting mandatory six counts. Qaf blue and verse-final silah are not enabled.']},null,2));
