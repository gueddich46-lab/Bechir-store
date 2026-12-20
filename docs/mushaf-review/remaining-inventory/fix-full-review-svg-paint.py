#!/usr/bin/env python3
"""Review-only compatibility patch. Preserve Quran text and vector geometry;
paint real SVG paths explicitly rather than relying on <use> inheritance.
"""
from pathlib import Path
import re,sys,hashlib,json
source,dest=map(Path,sys.argv[1:])
s=source.read_text(encoding='utf-8')
def replace(a,b):
    global s
    assert s.count(a)==1,a[:100]
    s=s.replace(a,b,1)
original=s
replace("#defs{position:absolute;width:0;height:0;overflow:hidden}", "#defs{position:absolute;width:0;height:0;overflow:hidden}.color-key{display:flex;flex-wrap:wrap;gap:5px;align-items:center;font-size:12px;margin-top:8px}.color-key span{display:inline-block;width:15px;height:15px;border-radius:50%;border:1px solid #8b8b8b}")
replace('<button id="toggle">إخفاء الألوان</button>', '<button id="toggle" type="button" aria-pressed="false">إخفاء الألوان</button>')
replace('</nav></header>', '</nav><div class="color-key" id="colorKey" aria-label="ألوان المعاينة"><b>الألوان:</b></div></header>')
replace("let night=false;try{night=localStorage.getItem('bechirMushafReviewNight')==='1'}catch(e){}", """let night=false,plainMode=false;try{night=localStorage.getItem('bechirMushafReviewNight')==='1'}catch(e){}
const nightPalette=['#e8eee9','#ff91b8','#ff7676','#ffb36a','#f8d46d','#b9c4c1','#93daa1','#9abaff','#61d7ff'];
const outlines=new Map(Array.from(document.querySelectorAll('#defs path'),p=>[p.id,p.getAttribute('d')]));
function ink(c){return (night?nightPalette:d.palette)[plainMode?0:c]}
function paint(p){const c=ink(Number(p.dataset.ink));p.setAttribute('fill',c);p.style.fill=c;p.style.display=plainMode&&p.dataset.overlay?'none':''}
function repaint(){reader.querySelectorAll('path[data-ink]').forEach(paint);const key=document.getElementById('colorKey');key.querySelectorAll('span').forEach(x=>x.remove());for(const [i,c] of (night?nightPalette:d.palette).entries()){if(i===0)continue;const item=document.createElement('span');item.style.backgroundColor=plainMode?ink(0):c;item.setAttribute('aria-label',c);key.append(item)}}""")
replace("b.textContent=night?'☀ نهاري':'☾ ليلي'}", "b.textContent=night?'☀ نهاري':'☾ ليلي';repaint()}")
replace("const u=document.createElementNS(ns,'use');u.setAttribute('href','#g'+gid);u.setAttribute('transform','translate('+x+' '+(-y)+') scale(1 -1)');u.setAttribute('fill',d.palette[c]);u.dataset.ink=String(c);u.style.setProperty('--ink','var(--ink-'+c+')');if(overlay)u.dataset.overlay='1';svg.append(u)", """const u=document.createElementNS(ns,'path');const outline=outlines.get('g'+gid);if(!outline)throw Error('Missing glyph outline '+gid);u.setAttribute('d',outline);u.setAttribute('transform','translate('+x+' '+(-y)+') scale(1 -1)');u.dataset.glyph=String(gid);u.dataset.ink=String(c);if(overlay)u.dataset.overlay='1';paint(u);svg.append(u)""")
replace("const plain=reader.classList.toggle('plain');document.getElementById('toggle').textContent=plain?'إظهار الألوان':'إخفاء الألوان'", "plainMode=!plainMode;reader.classList.toggle('plain',plainMode);const b=document.getElementById('toggle');b.textContent=plainMode?'إظهار الألوان':'إخفاء الألوان';b.setAttribute('aria-pressed',String(plainMode));repaint()")
# The data and the original SVG definitions must remain byte-for-byte identical.
def payload(t):
    return re.search(r'<script type="application/json" id="data">(.*?)</script>',t,re.S).group(1)
def defs(t):
    return re.search(r'<svg id="defs".*?</svg>',t,re.S).group()
assert payload(original)==payload(s) and defs(original)==defs(s)
dest.write_text(s,encoding='utf-8')
print(json.dumps({'dataUnchanged':True,'geometryDefinitionsUnchanged':True,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size,'reviewOnly':True}))
