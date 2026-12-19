#!/usr/bin/env python3
"""Original color transfer proof of concept: Al-Fatiha only, NOT an app/release asset.
Source: exact page image in previously verified 1.3 APK and its pinned Quran text.
CSS Custom Highlight ranges leave each verse as one text node (no insertion of
joiners, no splitting/replacing characters). Visual glyph/mark paint still needs
qualified review before production, especially the single madd sign.
"""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from base64 import b64encode
import json,re,sys

def require(ok,msg):
    if not ok: raise ValueError(msg)

def make(apk,output):
    data=json.loads(Path(__file__).with_name('fatiha_original_palette.json').read_text(encoding='utf-8'))
    require(not data['renderApproved'],'Pilot must stay review-only')
    with ZipFile(apk) as z:
        image=z.read('assets/pages/001.webp')
        require(sha256(image).hexdigest()==data['source']['sha256'],'Original page digest mismatch')
        raw=z.read('assets/large-reader-data.js').decode().strip()
        require(raw.startswith('window.MUSHAF_LARGE=') and raw.endswith(';'),'Unexpected bundled Quran data')
        large=json.loads(raw[len('window.MUSHAF_LARGE='):-1])
        require(large['source']=='18efc6e299a54d3ac36ec293f09dab634b3a4719','Source revision mismatch')
        font=z.read('assets/quran-reading.ttf')
    records=[]
    require(list(data['verses'])==[f'1:{i}' for i in range(1,8)],'Fatiha IDs')
    for ref,groups in data['verses'].items():
        text=large['verses'][ref][0]; seen=set(); intervals=[]
        for g in groups:
            word=g['word']; found=[m for m in re.finditer(r'\S+',text) if m.group()==word]
            require(len(found)==1,'Ambiguous anchored word '+ref+' '+word)
            for char,family,*occ in g['targets']:
                positions=[i for i,c in enumerate(word) if c==char]
                i=occ[0] if occ else 1
                require(1<=i<=len(positions) and (occ or len(positions)==1),'Ambiguous target '+ref)
                begin=found[0].start()+positions[i-1]
                require(begin not in seen and text[begin]==char,'Incorrect or duplicate target')
                require(family in ('blue','pink'),'Unknown source color family')
                seen.add(begin);intervals.append([begin,begin+1,family,f'U+{ord(char):04X}'])
        records.append({'ref':ref,'text':text,'ranges':sorted(intervals)})
    total=sum(len(r['ranges']) for r in records)
    require(total==23,'Unexpected pilot color count')
    payload=json.dumps(records,ensure_ascii=False).replace('<','\\u003c')
    page=HTML.replace('__RECORDS__',payload).replace('__FONT__',b64encode(font).decode()).replace('__IMAGE__',b64encode(image).decode())
    Path(output).write_text(page,encoding='utf-8')
    report={'result':'pilot_offsets_verified_only','reviewApproved':False,'source_scan_sha256':data['source']['sha256'],'ayahs':len(records),'letter_and_mark_targets':total,'visual_shaping_review':'required','full_quran_mapping':'not completed'}
    print(json.dumps(report))
    return report

HTML="""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>مراجعة نقل ألوان الفاتحة</title>
<style>@font-face{font-family:QuranReview;src:url(data:font/ttf;base64,__FONT__) format('truetype')}body{background:#fffdf5;color:#171b19;margin:12px;font:16px system-ui}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;max-width:1100px;margin:auto}.scan{width:100%;height:auto}.ayah{font:42px/2 QuranReview,serif;padding:8px;border-bottom:1px solid #ddd;white-space:normal}.verseNumber{font:16px system-ui;color:#8c692f;margin-inline-start:8px}::highlight(original-blue){color:#168fc2}::highlight(original-pink){color:#d36790}button{padding:8px;font:inherit}@media(max-width:720px){.grid{grid-template-columns:1fr}.ayah{font-size:34px}}</style>
<h1>نقل ألوان الفاتحة — عينة مراجعة</h1><p>التلوين التجريبي مبني على الصورة الأصلية، وليس محرك دار المعرفة. الألوان تقريب بصري للحبر؛ مواضع الحركات تحتاج مراجعة عرض متخصصة. لا يمثل المصحف كاملًا.</p><button id="toggle">إخفاء الألوان</button><div class="grid"><section><h2>الأصل المصور</h2><img class="scan" src="data:image/webp;base64,__IMAGE__" alt="صفحة الفاتحة الأصلية"></section><section><h2>النص الكبير</h2><div id="verses"></div></section></div>
<script type="application/json" id="data">__RECORDS__</script><script>
const records=JSON.parse(document.getElementById('data').textContent);const parts={blue:[],pink:[]};let colored=true;
if(!window.CSS||!CSS.highlights||!window.Highlight){document.body.dataset.paletteTest='unsupported';document.getElementById('toggle').disabled=true}
for(const r of records){const node=document.createTextNode(r.text),el=document.createElement('div');el.className='ayah';el.dataset.ref=r.ref;el.append(node);const num=document.createElement('span');num.className='verseNumber';num.textContent='﴿'+Number(r.ref.split(':')[1]).toLocaleString('ar')+'﴾';el.append(num);document.getElementById('verses').append(el);
for(const [a,b,family] of r.ranges){const range=new Range();range.setStart(node,Array.from(r.text).slice(0,a).join('').length);range.setEnd(node,Array.from(r.text).slice(0,b).join('').length);parts[family].push(range)}}
function show(){if(!CSS.highlights)return;for(const family of ['blue','pink']){const id='original-'+family;if(colored)CSS.highlights.set(id,new Highlight(...parts[family]));else CSS.highlights.delete(id)}document.getElementById('toggle').textContent=colored?'إخفاء الألوان':'إظهار الألوان'}
document.getElementById('toggle').onclick=()=>{colored=!colored;show()};show();
if(window.CSS&&CSS.highlights&&window.Highlight){document.body.dataset.paletteTest=parts.blue.length===22&&parts.pink.length===1&&records.every((r,i)=>document.querySelectorAll('.ayah')[i].firstChild.data===r.text)?'ranges-ok':'failed'}
</script></html>"""
if __name__=='__main__':make(*sys.argv[1:])
