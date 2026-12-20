#!/usr/bin/env python3
"""Review-only 604-page vector reader for the SCOPED diagnostic color candidate.
Uses the original signed APK text and font; no PDF scan, audio, rule engine
replacement or publication. Full Tajweed mapping remains incomplete.
"""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from io import BytesIO
from html import escape
from html.parser import HTMLParser
from functools import lru_cache
import json,re,sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen, replayRecording
from fontTools.pens.transformPen import TransformPen
import pathops

apk,report_path,out,candidate_path=map(Path,sys.argv[1:])
report=json.loads(report_path.read_text(encoding='utf8'))
assert report['approved_for_production'] is False
assert report['counts']['colored_codepoints']==102143 and report['counts']['mixed_color_cluster']==21
assert report['counts']['mixed_cluster_composite_mark']==277 and report['counts']['mixed_cluster_reordered_mark']==206
special={(x['ref'],x['start_offset'],x['end_offset']):x for x in report['unresolved_mixed_clusters']}
assert len(special)==21
proofs={(x['ref'],x['start_offset'],x['end_offset']):x for x in report['identified_mixed_clusters']}
assert len(proofs)==483 and not set(special)&set(proofs)
with ZipFile(apk) as z:
    def jsdata(path,prefix):
        s=z.read(path).decode().strip();assert s.startswith(prefix) and s.endswith(';')
        return json.loads(s[len(prefix):-1])
    data=jsdata('assets/large-reader-data.js','window.MUSHAF_LARGE=')
    pages=jsdata('assets/interactive-data.js','window.MUSHAF_DATA=')
    fontbytes=z.read('assets/quran-reading.ttf')
assert sha256(fontbytes).hexdigest()==report['font_sha256']=='794bac8dc9e83d1d620bc471ea694f5f31d0965ce8006490a79dfc51a2d283b3'
assert data['source']==report['existing_source_revision']
candidate=json.loads(candidate_path.read_text(encoding='utf8'))
assert candidate['source']==data['source']==report['existing_source_revision']
assert list(candidate['verses'])==list(data['verses'])
assert all(candidate['verses'][k][0]==data['verses'][k][0] for k in data['verses'])
data=candidate
refs=[f'{s}:{a}' for page in pages for s,a,_ in page]
assert len(pages)==604 and len(refs)==len(set(refs))==6236 and refs==list(data['verses'])
face=hb.Face(fontbytes);font=hb.Font(face);hb.ot_font_set_funcs(font);font.scale=(face.upem,face.upem)
tt=TTFont(BytesIO(fontbytes));glyphset=tt.getGlyphSet();names=tt.getGlyphOrder()
palette=['#171b19','#9a1040','#ff1f3a','#ff7a1a','#e8b830','#a5a3a4','#5e996e','#264f86','#12a8f0']
class Trace(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.stack=[];self.chars=[];self.colors=[]
    def handle_starttag(self,tag,attrs):
        assert tag=='span'
        color=dict(attrs).get('style','').removeprefix('color:').lower();assert color in palette[1:]
        self.stack.append(palette.index(color))
    def handle_endtag(self,tag):
        assert tag=='span' and self.stack;self.stack.pop()
    def handle_data(self,s):
        for c in s:
            if c=='\u200d':continue
            self.chars.append(c);self.colors.append(self.stack[-1] if self.stack else 0)

@lru_cache(maxsize=8192)
def shape(word,level):
    b=hb.Buffer();b.add_codepoints(list(map(ord,word)));b.direction='rtl';b.script='arab';b.language='ar'
    b.cluster_level=level;hb.shape(font,b)
    return tuple((i.codepoint,i.cluster,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
                 for i,p in zip(b.glyph_infos,b.glyph_positions))
def signature(rows):return tuple((g,xa,ya,xo,yo) for g,c,xa,ya,xo,yo in rows)
defs={}
@lru_cache(maxsize=None)
def glyph_info(name):
    p=SVGPathPen(glyphset);glyphset[name].draw(p)
    bp=BoundsPen(glyphset);glyphset[name].draw(bp)
    gid=len(defs);defs[name]=(gid,p.getCommands())
    return gid,bp.bounds

# Original glyph stays as base; overlay exclusive alif ink with lam priority.
# Color off hides overlay and returns exact original glyph.
@lru_cache(maxsize=2)
def overlay_info(name):
    glyph=tt['glyf'][name];assert glyph.isComposite()
    expected=('_alefar.fina.postLamIni','_wasla','_lamar.init.preAlef') if name=='uni06440671' else ('_alefar.fina.postLamMed','_lamar.medi.preAlef')
    components=[c.getComponentInfo() for c in glyph.components]
    assert tuple(n for n,t in components)==expected
    assert all(tuple(t[:4])==(1,0,0,1) for n,t in components)
    def commands(n,t=None):
        p=DecomposingRecordingPen(glyphset)
        glyphset[n].draw(TransformPen(p,t) if t else p)
        return p.value
    def path(cmds):
        p=pathops.Path();replayRecording(cmds,p.getPen());return p
    raw=commands(name)
    assert [cmd for n,t in components for cmd in commands(n,t)]==raw
    parts=[path(commands(n,t)) for n,t in components]
    alef=parts[0]
    if len(parts)==3:alef=pathops.op(alef,parts[1],pathops.PathOp.UNION)
    lam=parts[-1];original=path(raw)
    exclusive=pathops.op(alef,lam,pathops.PathOp.DIFFERENCE)
    assert list(exclusive.contours)
    assert not list(pathops.op(exclusive,lam,pathops.PathOp.INTERSECTION).contours)
    assert not list(pathops.op(pathops.op(exclusive,lam,pathops.PathOp.UNION),original,pathops.PathOp.XOR).contours)
    p=SVGPathPen(None);exclusive.draw(p);bp=BoundsPen(None);exclusive.draw(bp)
    assert bp.bounds
    key='review-alef-overlay-'+name;gid=len(defs);defs[key]=(gid,p.getCommands())
    return gid,bp.bounds

used=set();special_used=set();overrides=[];total_targets=0;word_count=0;global_top=tt['hhea'].ascent;global_bottom=tt['hhea'].descent
def word_run(ref,word,colors,offset):
    global global_top,global_bottom
    default=shape(word,hb.BufferClusterLevel.MONOTONE_GRAPHEMES)
    detail=shape(word,hb.BufferClusterLevel.CHARACTERS)
    if any(colors):
        assert signature(default)==signature(detail) and all(g!=0 for g,*_ in detail),ref
        rows=detail
    else:rows=default
    assert all(g!=0 for g,*_ in rows),ref
    # The shaped glyph IDs and positions are never recomputed after painting.
    starts=sorted({r[1] for r in rows});assert starts and starts[0]==0
    painted={};split={};overlays={}
    for start,end in zip(starts,starts[1:]+[len(word)]):
        indexes=[i for i,r in enumerate(rows) if r[1]==start]
        if not any(colors):continue
        cs=set(colors[start:end])
        if len(cs)==1:
            for i in indexes:painted[i]=next(iter(cs))
            continue
        key=(ref,offset+start,offset+end)
        if key in special:
            q=special[key];assert key not in special_used;special_used.add(key)
            assert q['source_colors']==[palette[c] if c else None for c in colors[start:end]]
            assert q['glyph_names']==[names[rows[i][0]] for i in indexes]
            assert start>0 and word[start-1]=='ل' and word[end-1] in ('ٱ','ا')
            assert all(c==0 for c in colors[start:end-1]) and colors[end-1]!=0
            lig='uni06440671' if word[end-1]=='ٱ' else 'uni06440627.fina'
            choices=[i for i,r in enumerate(rows) if names[r[0]]==lig and r[1]==start-1]
            assert len(choices)==1 and all(tt['GDEF'].table.GlyphClassDef.classDefs.get(names[rows[i][0]])==3 for i in indexes)
            j=choices[0];assert j not in split and j not in overlays
            painted[j]=colors[start-1]
            for i in indexes:painted[i]=0
            target=colors[end-1]
            if ref in ('76:4','49:11'):
                assert target==5
                overrides.append({'ref':ref,'offset':offset+end-1,'source_color':palette[target],'preview_color':palette[0],'reason':'selected user PDF printed alif dark, not gray; preview-only observation'})
                target=0
            if target!=colors[start-1]:
                overlays[j]=(lig,target)
            continue
        proof=proofs[key];assert key not in used;used.add(key)
        assert proof['source_colors']==[palette[c] if c else None for c in colors[start:end]]
        assert proof['glyph_names']==[names[rows[i][0]] for i in indexes]
        assert len(indexes)==1
        i=indexes[0]
        if 'reordered_mark_proof' in proof:
            q=proof['reordered_mark_proof'];assert q['mark_glyph_id']==rows[i][0] and q['nominal_mark_only']
            assert len([c for c in colors[start:end] if c])==1
            painted[i]=colors[start]
        elif 'composite_mark_proof' in proof:
            q=proof['composite_mark_proof'];assert q['glyph_id']==rows[i][0] and q['component_ink_disjoint'] and q['flattened_outline_equal']
            parts=[]
            for part in q['parts']:
                t=part['transform'];assert t[:4]==[1,0,0,1] and part['source_offset'] in range(start,end)
                assert part['color']==(palette[colors[part['source_offset']]] if colors[part['source_offset']] else None)
                parts.append((part['component'],t[4],t[5],colors[part['source_offset']]))
            split[i]=parts
        else:raise AssertionError('Unsupported proof')
    x=y=0;draw=[];bounds=[]
    def add(name,dx,dy,color):
        nonlocal draw,bounds
        gid,box=glyph_info(name)
        if box is None:return
        l,b,r,t=box;bounds.append((l+dx,b+dy,r+dx,t+dy))
        draw.append([gid,dx,dy,color])
    for i,(g,c,xa,ya,xo,yo) in enumerate(rows):
        dx=x+xo;dy=y+yo
        if i in split:
            for name,tx,ty,color in split[i]:add(name,dx+tx,dy+ty,color)
        else:add(names[g],dx,dy,painted.get(i,0))
        if i in overlays:
            lig,color=overlays[i];gid,box=overlay_info(lig)
            l,b,r,t=box;bounds.append((l+dx,b+dy,r+dx,t+dy))
            draw.append([gid,dx,dy,color,1])
        x+=xa;y+=ya
    left=min([0]+[b[0] for b in bounds]);right=max([x]+[b[2] for b in bounds])
    global_bottom=min([global_bottom]+[b[1] for b in bounds]);global_top=max([global_top]+[b[3] for b in bounds])
    return [left,max(1,right-left),draw]

# Exact printed observations for the two suppressed isolated-letter openings.
# Pin original glyphs/positions and paint them without reshaping or touching the Quran text.
opening_observations={
    '19:1':('كٓهيعٓصٓ',[[54,552,-828,0],[146,0,0,0],[54,2569,-527,0],[26,2366,0,0],[18,3222,0,0],[48,3754,0,0],[54,4888,-97,0],[80,4760,0,0]],(0,1,2,3,6,7)),
    '42:2':('عٓسٓقٓ',[[54,400,-587,0],[116,0,0,0],[54,1839,-666,0],[3,1317,0,0],[54,3025,-300,0],[49,2793,0,0]],(0,1,2,3,4,5)),
}
opening_overrides=[]
packed=[];pos=0
for page in pages:
    page_verses=[]
    for surah,ayah,_ in page:
        ref=f'{surah}:{ayah}';assert ref==refs[pos];pos+=1
        plain,markup=data['verses'][ref];t=Trace();t.feed(markup);t.close()
        assert not t.stack and ''.join(t.chars)==plain
        total_targets+=sum(bool(c) for c in t.colors)
        runs=[]
        for m in re.finditer(r'\S+',plain):
            runs.append(word_run(ref,m.group(),t.colors[m.start():m.end()],m.start()));word_count+=1
        if ref in opening_observations:
            expected,draw,targets=opening_observations[ref]
            assert plain==expected and len(runs)==1 and not any(t.colors) and runs[0][2]==draw,ref
            for i in targets:runs[0][2][i][3]=1
            assert len(targets)==len([c for c in plain if c in 'كعصسقٓ'])
            opening_overrides.append({'ref':ref,'colored_codepoints':len(targets),'painted_glyphs':list(targets),'color':palette[1],'reason':'printed color observation only; unresolved engine rule unchanged'})
        page_verses.append([ref,plain,runs])
    packed.append(page_verses)
assert total_targets==102143 and word_count==77631 and pos==6236 and used==set(proofs) and special_used==set(special)
assert len(overrides)==2 and len(opening_overrides)==2 and sum(x['colored_codepoints'] for x in opening_overrides)==12
payload={'pages':packed,'upem':face.upem,'top':global_top,'bottom':global_bottom,'palette':palette}
payload=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
symbols=''.join(f'<path id="g{gid}" d="{escape(d,quote=True)}"/>' for gid,d in defs.values() if d)
html="""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>مصحف بشير — قارئ مراجعة</title>
<style>body{margin:0;background:#fffdf5;color:#171b19;font:16px system-ui}header{position:sticky;top:0;background:#fffdf5;border-bottom:1px solid #ddd;padding:12px;z-index:1}h1{font-size:20px;margin:0 0 5px}p{margin:5px 0;font-size:13px}nav{display:flex;gap:7px;align-items:center;flex-wrap:wrap;margin-top:8px}button,input{font:inherit}button{padding:7px;border:1px solid #aaa;border-radius:8px;background:white}input[type=number]{width:65px;padding:6px}main{padding:10px 12px;max-width:900px;margin:auto;--quran-size:34px}.ayah{display:flex;flex-wrap:wrap;gap:0 .2em;align-items:center;font-size:var(--quran-size);border-bottom:1px solid #e9dfcc;padding:7px 0;direction:rtl}.ayah svg{flex:none;max-width:100%;overflow:visible}.ayah small{color:#8b6535;font:15px system-ui}main.plain .ayah use{fill:#171b19}main.plain .ayah use[data-overlay]{display:none}#defs{position:absolute;width:0;height:0;overflow:hidden}html.night{color-scheme:dark;--ink-0:#e8eee9;--ink-1:#ff91b8;--ink-2:#ff7676;--ink-3:#ffb36a;--ink-4:#f8d46d;--ink-5:#b9c4c1;--ink-6:#93daa1;--ink-7:#9abaff;--ink-8:#61d7ff}html.night body,html.night header{background:#121c1a;color:#e8eee9}html.night header,html.night .ayah{border-color:#30453e}html.night button,html.night input{background:#263e35;color:#e8eee9;border-color:#648477}html.night .ayah small{color:#e6d29a}html.night main:not(.plain) .ayah use[data-ink]{fill:var(--ink)}html.night main.plain .ayah use{fill:var(--ink-0)}html.night #night{background:#e8d196;color:#182a25}</style>
<header><h1>مصحف بشير — قارئ مراجعة فقط</h1><p>٦٠٤ صفحات للمراجعة التقنية للألوان الجديدة؛ ليست مصحفًا معتمدًا للتلاوة ولا تشمل تحققًا شرعيًا كاملًا. لا يوجد صوت في هذه المعاينة.</p><nav><button id="prev">السابق</button><input id="page" type="number" min="1" max="604" value="1" aria-label="الصفحة"><span>من ٦٠٤</span><button id="next">التالي</button><button id="toggle">إخفاء الألوان</button><button id="night" type="button" aria-pressed="false">☾ ليلي</button><label>حجم الخط <input id="size" type="range" min="24" max="52" value="34"></label></nav></header>
<svg id="defs" aria-hidden="true" xmlns="http://www.w3.org/2000/svg"><defs>__SYMBOLS__</defs></svg><main id="reader"></main>
<script type="application/json" id="data">__DATA__</script><script>
const d=JSON.parse(document.getElementById('data').textContent);const reader=document.getElementById('reader'),input=document.getElementById('page'),ns='http://www.w3.org/2000/svg',height=d.top-d.bottom;
let night=false;try{night=localStorage.getItem('bechirMushafReviewNight')==='1'}catch(e){}
function syncNight(){document.documentElement.classList.toggle('night',night);const b=document.getElementById('night');b.setAttribute('aria-pressed',String(night));b.textContent=night?'☀ نهاري':'☾ ليلي'}
function setNight(value){night=Boolean(value);try{localStorage.setItem('bechirMushafReviewNight',night?'1':'0')}catch(e){}syncNight()}
document.getElementById('night').onclick=()=>setNight(!night);syncNight();
function show(n){n=Math.max(1,Math.min(604,Math.round(Number(n)||1)));input.value=n;reader.replaceChildren();let words=0;
for(const [ref,plain,runs] of d.pages[n-1]){const el=document.createElement('div');el.className='ayah';el.setAttribute('aria-label',plain);el.dataset.ref=ref;
for(const [left,width,draw] of runs){words++;const svg=document.createElementNS(ns,'svg');svg.setAttribute('aria-hidden','true');svg.setAttribute('viewBox',[left,-d.top,width,height].join(' '));svg.style.width=(width/d.upem)+'em';svg.style.height=(height/d.upem)+'em';
for(const [gid,x,y,c,overlay] of draw){const u=document.createElementNS(ns,'use');u.setAttribute('href','#g'+gid);u.setAttribute('transform','translate('+x+' '+(-y)+') scale(1 -1)');u.setAttribute('fill',d.palette[c]);u.dataset.ink=String(c);u.style.setProperty('--ink','var(--ink-'+c+')');if(overlay)u.dataset.overlay='1';svg.append(u)}el.append(svg)}
const a=document.createElement('small');a.textContent='﴿'+ref.split(':')[1]+'﴾';el.append(a);reader.append(el)}
document.getElementById('prev').disabled=n===1;document.getElementById('next').disabled=n===604;document.body.dataset.page=String(n);document.body.dataset.words=String(words);document.body.dataset.reviewTest='rendered';scrollTo(0,0)}
document.getElementById('prev').onclick=()=>show(+input.value-1);document.getElementById('next').onclick=()=>show(+input.value+1);input.onchange=()=>show(input.value);document.getElementById('toggle').onclick=()=>{const plain=reader.classList.toggle('plain');document.getElementById('toggle').textContent=plain?'إظهار الألوان':'إخفاء الألوان'};document.getElementById('size').oninput=e=>reader.style.setProperty('--quran-size',e.target.value+'px');show(1);
</script></html>""".replace('__SYMBOLS__',symbols).replace('__DATA__',payload)
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(html,encoding='utf8')
print('Full digital review reader:',json.dumps({'pages':len(packed),'ayahs':pos,'words':word_count,'candidate_targets':total_targets,'printed_observation_override':overrides,'opening_overrides':opening_overrides,'preview_targets':total_targets-len(overrides)+sum(x['colored_codepoints'] for x in opening_overrides),'mixed_proofs_used':len(used),'lam_alif_proofs_used':len(special_used),'unique_glyphs':len(defs),'html_bytes':out.stat().st_size,'production_approved':False}))
