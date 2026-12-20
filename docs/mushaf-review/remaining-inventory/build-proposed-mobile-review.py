#!/usr/bin/env python3
"""Isolated mobile preview of the 66 proposed color targets only.
Does not include existing full tajweed palette, audio, or approved recitation content.
"""
import collections, hashlib, json, re, sys, unicodedata
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from html import escape
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

apk, candidate_file, proposal_file, geometry_file, output_file=map(Path,sys.argv[1:])
with ZipFile(apk) as z:
    fb=z.read('assets/quran-reading.ttf')
    raw=z.read('assets/large-reader-data.js').decode().strip()
    assert raw.startswith('window.MUSHAF_LARGE=') and raw.endswith(';')
    original=json.loads(raw[len('window.MUSHAF_LARGE='):-1])
candidate=json.loads(candidate_file.read_text())
proposal=json.loads(proposal_file.read_text())
geometry=json.loads(geometry_file.read_text())
assert geometry['reviewApproved'] is False and geometry['publicationApproved'] is False
assert geometry['counts']['paint_plan_verified']==66 and geometry['sameGlyphIdsAndPositions']
assert not geometry['counts'].get('needs_separate_outline_proof',0)
assert hashlib.sha256(fb).hexdigest()==geometry['fontSha256']=='794bac8dc9e83d1d620bc471ea694f5f31d0965ce8006490a79dfc51a2d283b3'
assert original['source']==candidate['source']==proposal['engineRevision']
assert len(candidate['verses'])==len(original['verses'])==6236
assert all(t[0]==original['verses'][r][0] for r,t in candidate['verses'].items())
face=hb.Face(fb);font=hb.Font(face);hb.ot_font_set_funcs(font);font.scale=(face.upem,face.upem)
tt=TTFont(BytesIO(fb));gs=tt.getGlyphSet();names=tt.getGlyphOrder();cmap=tt.getBestCmap()
gdef=tt['GDEF'].table.GlyphClassDef.classDefs
palette={'#a5a3a4':1,'#9a1040':2}
byref=collections.defaultdict(dict)
for t in proposal['proposedTargets']:
    assert t['offset'] not in byref[t['ref']]
    byref[t['ref']][t['offset']]=t
assert len(byref)==58 and sum(map(len,byref.values()))==66
proofs={(a['ref'],a['start'],a['end']):a for a in geometry['details']}
assert len(proofs)==66
used=set();symbols={};top=tt['hhea'].ascent;bottom=tt['hhea'].descent
def shape(word,level):
    b=hb.Buffer();b.add_codepoints(list(map(ord,word)));b.direction='rtl';b.script='arab';b.language='ar';b.cluster_level=level;hb.shape(font,b)
    return [(i.codepoint,i.cluster,p.x_advance,p.y_advance,p.x_offset,p.y_offset) for i,p in zip(b.glyph_infos,b.glyph_positions)]
def sig(rows):return [(g,xa,ya,xo,yo) for g,c,xa,ya,xo,yo in rows]
def outline(g):
    if g not in symbols:
        name=names[g];p=SVGPathPen(gs);gs[name].draw(p);bp=BoundsPen(gs);gs[name].draw(bp);symbols[g]=(p.getCommands(),bp.bounds)
    return symbols[g]
def mapping(word,s,e,glyphs,colors):
    if len(set(colors))==1:return [colors[0]]*len(glyphs)
    assert len(glyphs)==e-s
    out=[];taken=set()
    for g in glyphs:
        n=names[g];cl=gdef.get(n,0);assert cl in (1,3)
        matches=[i for i in range(s,e) if (nom:=cmap.get(ord(word[i]))) and (cl==3)==unicodedata.category(word[i]).startswith('M') and (n==nom or n.startswith(nom+'.'))]
        assert len(matches)==1 and matches[0] not in taken;taken.add(matches[0]);out.append(colors[matches[0]-s])
    assert taken==set(range(s,e));return out
def word_run(ref,word,offset):
    global top,bottom
    a=shape(word,hb.BufferClusterLevel.MONOTONE_GRAPHEMES);rows=shape(word,hb.BufferClusterLevel.CHARACTERS)
    assert sig(a)==sig(rows) and all(g for g,*_ in rows)
    starts=sorted({r[1] for r in rows});assert starts[0]==0
    paint={}
    for s,e in zip(starts,starts[1:]+[len(word)]):
        key=(ref,offset+s,offset+e)
        hits=[i for i in range(offset+s,offset+e) if i in byref[ref]]
        if not hits:continue
        q=proofs[key];assert q['status']=='paint_plan_verified' and q['targets']==hits
        used.add(key)
        indexes=[i for i,r in enumerate(rows) if r[1]==s];glyphs=[rows[i][0] for i in indexes]
        assert [names[g] for g in glyphs]==q['glyph_names']
        old=mapping(word,s,e,glyphs,q['originalColors']);new=mapping(word,s,e,glyphs,q['proposedColors'])
        for i,o,n in zip(indexes,old,new):
            if o!=n:assert o is None and n in palette;paint[i]=palette[n]
    x=y=0;bounds=[];draw=[]
    for i,(g,c,xa,ya,xo,yo) in enumerate(rows):
        d,b=outline(g);dx=x+xo;dy=y+yo
        if d and b:
            l,lo,r,hi=b;bounds.append((l+dx,lo+dy,r+dx,hi+dy))
            draw.append([g,dx,dy,paint.get(i,0)])
            if i in paint:assert d
        else:assert i not in paint
        x+=xa;y+=ya
    left=min([0]+[b[0] for b in bounds]);right=max([x]+[b[2] for b in bounds])
    top=max([top]+[b[3] for b in bounds]);bottom=min([bottom]+[b[1] for b in bounds])
    return [left,max(1,right-left),draw]

entries=[]
for ref in byref:
    plain=candidate['verses'][ref][0]
    for i,t in byref[ref].items():assert plain[i]==t['char']
    runs=[word_run(ref,m.group(),m.start()) for m in re.finditer(r'\S+',plain)]
    entries.append(dict(ref=ref,plain=plain,runs=runs,targets=len(byref[ref])))
assert used==set(proofs)
data=json.dumps(dict(entries=entries,upem=face.upem,top=top,bottom=bottom),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
defs=''.join(f'<path id="g{g}" d="{escape(d,quote=True)}"/>' for g,(d,b) in symbols.items() if d)
html="""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>مصحف بشير — معاينة التصحيحات</title>
<style>
:root{color-scheme:light;--bg:#fffdf5;--panel:#fff;--ink:#171b19;--gray:#a5a3a4;--red:#9a1040;--border:#ded8c8}
:root.night{color-scheme:dark;--bg:#121c1a;--panel:#263e35;--ink:#e8eee9;--gray:#b9c4c1;--red:#ff91b8;--border:#405d51}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px system-ui}header{padding:14px 16px;border-bottom:1px solid var(--border)}h1{font-size:19px;margin:0 0 5px}p{font-size:14px;margin:8px 0;line-height:1.6}main{max-width:780px;margin:auto;padding:16px}nav,.controls{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:12px 0}button,select,input{font:inherit}button,select{padding:10px 12px;border:1px solid var(--border);border-radius:10px;background:var(--panel);color:var(--ink)}button:disabled{opacity:.5}select{flex:1;min-width:100px}article{border:1px solid var(--border);border-radius:15px;padding:12px;background:var(--panel)}#verse{font-size:var(--size,36px);display:flex;gap:0 .2em;flex-wrap:wrap;direction:rtl;align-items:center}#verse svg{flex:none;max-width:100%;overflow:visible}use[data-ink="0"]{fill:var(--ink)}use[data-ink="1"]{fill:var(--gray)}use[data-ink="2"]{fill:var(--red)}.mono use{fill:var(--ink)}#defs{position:absolute;width:0;height:0;overflow:hidden}.count{font-size:14px;color:var(--ink)}button:focus-visible,select:focus-visible{outline:2px solid #729e89}
</style><header><h1>مصحف بشير — معاينة التصحيحات</h1><p>مراجعة تقنية فقط لـ58 آية. تظهر الألوان الجديدة وحدها؛ هذه ليست النسخة الرسمية ولا مصحفًا معتمدًا للتلاوة.</p></header><main><nav><button id="prev">السابق</button><select id="pick" aria-label="السورة والآية"></select><button id="next">التالي</button></nav><div class="controls"><button id="night" aria-pressed="false">الوضع الليلي</button><button id="toggle" aria-pressed="false">إخفاء الألوان</button><label>حجم الخط <input id="size" type="range" min="24" max="52" value="36"></label></div><article><p id="count" class="count"></p><div id="verse"></div></article></main><svg id="defs" aria-hidden="true"><defs>__DEFS__</defs></svg><script type="application/json" id="data">__DATA__</script><script>
const d=JSON.parse(document.getElementById('data').textContent),v=document.getElementById('verse'),pick=document.getElementById('pick'),ns='http://www.w3.org/2000/svg';let idx=0,night=false,mono=false;
try{night=localStorage.getItem('bechirProposalNight')==='1'}catch(e){}
function theme(){document.documentElement.classList.toggle('night',night);document.getElementById('night').setAttribute('aria-pressed',String(night))}
theme();d.entries.forEach((e,i)=>{const o=document.createElement('option');o.value=i;o.textContent='السورة '+e.ref.split(':')[0]+' — الآية '+e.ref.split(':')[1];pick.append(o)})
function show(i){idx=Math.max(0,Math.min(d.entries.length-1,Number(i)));pick.value=idx;v.replaceChildren();const e=d.entries[idx];v.setAttribute('aria-label',e.plain);v.dataset.ref=e.ref;
for(const [left,width,draw] of e.runs){const s=document.createElementNS(ns,'svg');s.setAttribute('aria-hidden','true');s.setAttribute('viewBox',[left,-d.top,width,d.top-d.bottom].join(' '));s.style.width=(width/d.upem)+'em';s.style.height=((d.top-d.bottom)/d.upem)+'em';for(const [id,x,y,c] of draw){const u=document.createElementNS(ns,'use');u.setAttribute('href','#g'+id);u.setAttribute('transform','translate('+x+' '+(-y)+') scale(1 -1)');u.dataset.ink=c;s.append(u)}v.append(s)}
document.getElementById('count').textContent=(idx+1)+' / '+d.entries.length+'  —  '+e.targets+' موضع لوني مقترح';document.getElementById('prev').disabled=idx===0;document.getElementById('next').disabled=idx===d.entries.length-1;document.body.dataset.ready='1'}
pick.onchange=()=>show(pick.value);document.getElementById('prev').onclick=()=>show(idx-1);document.getElementById('next').onclick=()=>show(idx+1);
document.getElementById('night').onclick=()=>{night=!night;try{localStorage.setItem('bechirProposalNight',night?'1':'0')}catch(e){}theme()};
document.getElementById('toggle').onclick=()=>{mono=!mono;v.classList.toggle('mono',mono);document.getElementById('toggle').setAttribute('aria-pressed',String(mono));document.getElementById('toggle').textContent=mono?'إظهار الألوان':'إخفاء الألوان'};
document.getElementById('size').oninput=e=>v.style.setProperty('--size',e.target.value+'px');show(0);
</script>""".replace('__DEFS__',defs).replace('__DATA__',data)
output_file.parent.mkdir(parents=True,exist_ok=True);output_file.write_text(html)
print(json.dumps({'verses':len(entries),'verified_clusters':len(used),'targets':sum(e['targets'] for e in entries),'bytes':output_file.stat().st_size,'review_only':True}))
