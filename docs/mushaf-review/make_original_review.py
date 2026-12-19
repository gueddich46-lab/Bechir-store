#!/usr/bin/env python3
"""Create a LOCAL, non-distributable review page from the existing 1.3.0 APK.
Usage: python make_original_review.py BECHIR-MUSHAF-1.3.0-SIGNED.apk local-review.html
The input APK should separately pass its official SHA256 and signer checks.
Neither review geometry nor sample color comparisons are approved for production.
"""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from base64 import b64encode
from html import escape
from html.parser import HTMLParser
import json, re, sys

PILOT=Path(__file__).with_name('original_geometry_pilot.json')
class SafeSpans(HTMLParser):
    """Keep only safe span structure/color and text, rejecting other markup."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[];self.plain=[];self.depth=0
    def handle_starttag(self,tag,attrs):
        if tag!='span': raise ValueError('Unexpected rendered tag '+tag)
        at=dict(attrs)
        if any(k not in ('class','style','title','data-rule','data-rules','data-hukum','data-class','data-topic','aria-label') for k in at): raise ValueError('Unexpected rendered attribute')
        col=re.search(r'(?:^|;)\s*color\s*:\s*(#[0-9a-fA-F]{6})(?:\s*(?:;|$))',at.get('style') or '')
        self.parts.append('<span'+(' style="color:'+col.group(1)+'"' if col else '')+(' title="'+escape(at['title'],quote=True)+'"' if at.get('title') else '')+'>')
        self.depth+=1
    def handle_endtag(self,tag):
        if tag!='span' or self.depth<1: raise ValueError('Unexpected end tag')
        self.depth-=1;self.parts.append('</span>')
    def handle_data(self,data):
        self.plain.append(data);self.parts.append(escape(data))
    def handle_comment(self,data): raise ValueError('Unexpected comment')
    def handle_decl(self,data): raise ValueError('Unexpected declaration')

def safe_html(text,colored):
    parser=SafeSpans();parser.feed(colored);parser.close()
    if parser.depth or ''.join(parser.plain).replace('\u200d','')!=text:
        raise ValueError('Rendered verse differs from bundled source text')
    return ''.join(parser.parts)

def make(apk,out):
    pilot=json.loads(PILOT.read_text(encoding='utf-8'))
    assert pilot['renderApproved'] is False
    with ZipFile(apk) as z:
        data=z.read('assets/large-reader-data.js').decode('utf-8').strip()
        assert data.startswith('window.MUSHAF_LARGE=') and data.endswith(';')
        large=json.loads(data[len('window.MUSHAF_LARGE='):-1])
        assert len(large['verses'])==6236
        assert large['source']=='18efc6e299a54d3ac36ec293f09dab634b3a4719'
        font=b64encode(z.read('assets/quran-reading.ttf')).decode('ascii') if 'assets/quran-reading.ttf' in z.namelist() else ''
        selected={}
        for p in pilot['pages']:
            raw=z.read(f"assets/pages/{p['page']:03}.webp")
            assert sha256(raw).hexdigest()==p['sha256'],'Original page hash mismatch'
            p['image']='data:image/webp;base64,'+b64encode(raw).decode('ascii')
            allrects=[]
            for s,a,rects in p['verses']:
                ref=f'{s}:{a}'
                text,html=large['verses'][ref]
                selected[ref]=safe_html(text,html)
                for l,t,r,b in rects:
                    assert 0<=l<r<=p['width'] and 0<=t<b<=p['height']
                    assert not any(min(r,x2)>max(l,x1) and min(b,y2)>max(t,y1) for x1,y1,x2,y2 in allrects)
                    allrects.append((l,t,r,b))
    payload=json.dumps({'pages':pilot['pages'],'verses':selected},ensure_ascii=False).replace('<','\\u003c')
    font_css='@font-face{font-family:QuranReview;src:url(data:font/ttf;base64,'+font+') format(\'truetype\');}' if font else ''
    output=PAGE.replace('__PAYLOAD__',payload).replace('__FONT__',font_css)
    Path(out).write_text(output,encoding='utf-8')
    print('LOCAL review generated: 2 original pages, 12 verses, no approval or publication.')

PAGE="""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>مراجعة تجويد مصحف بشير</title>
<style>__FONT__body{font:16px system-ui,sans-serif;background:#f5f2e8;color:#183b30;margin:12px}h1{font-size:20px}button,select{font:inherit;padding:9px;margin:4px;border:1px solid #8ca596;border-radius:8px;background:white;color:#173b30}.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;max-width:1100px;margin:auto}section{background:white;border-radius:10px;padding:12px;min-width:0}.scan{position:relative;width:100%;direction:ltr}.scan img{display:block;width:100%;height:auto}.region{position:absolute;border:2px solid transparent;box-sizing:border-box;cursor:pointer}.region:focus-visible,.region.selected{border-color:#26734f;background:#5ba45728}.geometry .region{border-color:#637a67}.verse{font:32px/2 QuranReview,'Noto Naskh Arabic',serif;direction:rtl}.plain .verse span{color:inherit!important}#status{min-height:2em;font-weight:bold}@media(max-width:700px){.grid{grid-template-columns:1fr}.verse{font-size:28px}}</style>
<h1>مراجعة التجويد واللمس — نموذج محلي غير معتمد</h1><p>اختر آية من الصورة لتقارن التلوين الأصلي بعرض القراءة الكبيرة 1.3.0. لا يشغّل هذا النموذج صوتًا، ولا يغير المصحف. مناطق اللمس مبدئية وتحتاج مراجعة.</p><select id="page" aria-label="صفحة المراجعة"></select><button id="boxes" aria-pressed="false">إظهار مناطق اللمس</button><button id="colors" aria-pressed="true">إخفاء ألوان القراءة الكبيرة</button><div class="grid"><section><h2>الصورة الأصلية</h2><div class="scan" id="scan"></div></section><section id="reading"><h2>القراءة الكبيرة الحالية</h2><p id="status" role="status"></p><div class="verse" id="verse"></div><p>الألوان في النسخة الحالية تتبع نظام دار المعرفة، وليس مفتاح هذه الصورة. لا تُعتمد أي مطابقة تلقائية.</p></section></div>
<script type="application/json" id="data">__PAYLOAD__</script><script>
const data=JSON.parse(document.getElementById('data').textContent),page=document.getElementById('page'),scan=document.getElementById('scan'),status=document.getElementById('status'),verse=document.getElementById('verse');
for(const p of data.pages){const opt=document.createElement('option');opt.value=p.page;opt.textContent='صفحة '+p.page;page.append(opt)}
function show(ref){status.textContent='السورة والآية: '+ref;verse.innerHTML=data.verses[ref];for(const b of scan.querySelectorAll('.region'))b.classList.toggle('selected',b.dataset.ref===ref)}
function display(){const p=data.pages.find(x=>x.page===Number(page.value));scan.replaceChildren();const im=document.createElement('img');im.src=p.image;im.alt='صفحة المصحف الأصلية '+p.page;scan.append(im);for(const [s,a,rects] of p.verses){const ref=s+':'+a;for(const [l,t,r,b] of rects){const el=document.createElement('div');el.className='region';el.tabIndex=0;el.setAttribute('role','button');el.setAttribute('aria-label','الآية '+ref);el.dataset.ref=ref;Object.assign(el.style,{left:l/p.width*100+'%',top:t/p.height*100+'%',width:(r-l)/p.width*100+'%',height:(b-t)/p.height*100+'%'});el.onclick=()=>show(ref);el.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();show(ref)}};scan.append(el)}}show(p.verses[0].slice(0,2).join(':'))}
page.onchange=display;document.getElementById('boxes').onclick=e=>{const on=scan.classList.toggle('geometry');e.target.setAttribute('aria-pressed',String(on));e.target.textContent=on?'إخفاء مناطق اللمس':'إظهار مناطق اللمس'};document.getElementById('colors').onclick=e=>{const plain=document.getElementById('reading').classList.toggle('plain');e.target.setAttribute('aria-pressed',String(!plain));e.target.textContent=plain?'إظهار ألوان القراءة الكبيرة':'إخفاء ألوان القراءة الكبيرة'};display();
</script></html>"""
if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit(__doc__)
    make(sys.argv[1],sys.argv[2])
