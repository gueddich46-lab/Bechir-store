/**
 * BECHIR MUSHAF — phase 1, original printed Tajweed palette audit.
 * Review-only: never imported by the Android app or build.
 * Run: node original_palette_audit.mjs /path/to/pinned/packages/rules/rules.json
 * Source scan: ahmedabdalharith/Quran-Mushaf-Data
 * revision efe98319069abf77199bfa2e55a7191f12615bea
 * Legend inspected on pp. 2, 3, 282; identical in the three sampled images.
 * Exact glyph/mark ranges still need alignment and qualified review.
 */
import fs from 'node:fs';
import assert from 'node:assert/strict';

const scanEvidence = [
  {page:1, sha256:'5b9ee8f61d190312d6806967323e5d761bd724a24f9246c6d9652ad8b14b93e5', range:'1:1-7', legend:false},
  {page:2, sha256:'a2ae2031bd6b2871cf33e0727f183f0da4be20f9fdebad5b19d74af4c1f5eb75', range:'2:1-5', legend:true},
  {page:3, sha256:'dbb52c99246ae7a6bf31e2c9e030af17ee032f8bfca9d8e30059e50853da7d50', range:'2:6-16', legend:true},
  {page:282, sha256:'db652877e789643d224036435bc81efbd66c7443cc3f6be25a78358b7602cac0', range:'17:1-7', legend:true}
];
// Colour families transcribed from the printed legend, NOT exact ink RGB values.
// Hukum identifiers are proposed links for audit, NOT approved span mappings.
// Do not colour an entire hukum span: the scan may mark only a letter or diacritic.
const groups = [
  ['إقلاب','pink',['iqlab-noon','iqlab-tanween']],
  ['غنة','pink',['noon-mushaddadah','meem-mushaddadah']],
  ['إدغام','pink',['idgham-bi-ghunnah-noon','idgham-bi-ghunnah-tanween','idgham-shafawi-meem']],
  ['إدغام بلا غنة','green',['idgham-bila-ghunnah-noon','idgham-bila-ghunnah-tanween']],
  ['إخفاء','green',['ikhfa-haqiqi-noon','ikhfa-haqiqi-tanween','ikhfa-shafawi-meem']],
  ['مد متصل','pink',['madd-muttasil']],
  ['مد منفصل','green',['madd-munfasil']],
  ['المد اللازم','pink',['madd-lazim-kalimi-muthaqqal','madd-lazim-kalimi-mukhaffaf','madd-lazim-harfi']],
  ['صلة كبرى','green',['madd-silah-kubra']],
  ['صلة صغرى','black',['madd-silah-sughra']],
  ['إظهار','black',['izhar-halqi-noon','izhar-halqi-tanween','izhar-shafawi-meem','izhar-mutlaq']],
  ['قلقلة','green',['qalqalah-sughra','qalqalah-mutatarrifa','qalqalah-kubra']],
  ['مد طبيعي','black',['madd-tabee-kalimi']],
  ['لا يلفظ','blue',['silent-letter','suqut-hamzat-al-wasl','laam-shamsiyyah']]
];
const observations = [
  {page:3, verse:'2:6', word:'إن', visual:'pink shadda/diacritic; not entire word'},
  {page:3, verse:'2:6', word:'أنذرتهم', visual:'green noon'},
  {page:3, verse:'2:6', word:'كفروا', visual:'blue final unpronounced alif'},
  {page:3, verse:'2:6', word:'سواء', visual:'pink madd mark; not entire word'},
  {page:3, verse:'2:8', word:'هم بمؤمنين', visual:'green meem in first word'},
  {page:3, verse:'2:7', word:'غشاوة', visual:'pink printed waqf mark nearby; do not treat waqf as a Tajweed colour span'}
];
const file=process.argv[2];
assert.ok(file,'Provide the pinned rules.json path');
const corpus=JSON.parse(fs.readFileSync(file,'utf8'));
assert.equal(corpus.version,'0.5.0');
assert.equal(corpus.riwayah,'hafs-an-asim');
const ids=new Set();
const checked=groups.map(([label,colour,hukums])=>{
  const details=hukums.map(hukum=>{
    assert.ok(!ids.has(hukum),'Duplicate hukum '+hukum);ids.add(hukum);
    const rules=corpus.rules.filter(r=>r.hukum===hukum);
    assert.ok(rules.length,'Unrecognised hukum '+hukum);
    const eligible=rules.filter(r=>r.status==='stable'&&!r.needsReview&&!(r.disputed&&!r.disputed.resolved_by));
    const excluded=rules.filter(r=>!eligible.includes(r));
    return {hukum,eligibleForFurtherAlignment:eligible.map(r=>r.id),excluded:excluded.map(r=>({id:r.id,status:r.status,needsReview:!!r.needsReview,unresolvedDispute:!!(r.disputed&&!r.disputed.resolved_by)}))};
  });
  return {label,colour,details,renderApproved:false};
});
const unmapped=[...new Set(corpus.rules.map(r=>r.hukum))].filter(h=>!ids.has(h));
// No approval inferred even for stable rules. Some glyph/mark segmentation and
// recitation contexts differ across print layouts. Do not use this as a render scheme.
const report={stage:'review-only',renderApproved:false,publicationApproved:false,baseVersion:'1.3.0',ruleSourceRevision:'18efc6e299a54d3ac36ec293f09dab634b3a4719',scanEvidence,observations,groups:checked,unmapped,required:['exact glyph/mark alignment','qualified review of matched and excluded rules, including waqf and cross-ayah context','verified rights for any newly distributed page data','text roundtrip checks across all 6236 ayahs','physical device playback and zoom tests']};
console.log(JSON.stringify(report,null,2));
