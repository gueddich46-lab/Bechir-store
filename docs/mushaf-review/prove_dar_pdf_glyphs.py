#!/usr/bin/env python3
"""Review-only glyph rendering. Do not import into production or certify Tajweed.
Shape with the APK's own font; never substitute a glyph or a Quran character.
A colored target must map unambiguously to separate glyph(s). Reject mixed
ligatures and explicitly report targets that cannot be rendered faithfully.
"""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from io import BytesIO
from collections import Counter
from html import escape
from html.parser import HTMLParser
import json, re, sys, unicodedata
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

apk, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)
source = json.loads(Path(__file__).with_name('dar_pdf_color_observations.json').read_text(encoding='utf8'))
assert not source['reviewApproved']
with ZipFile(apk) as z:
    raw=z.read('assets/large-reader-data.js').decode().strip()
    assert raw.startswith('window.MUSHAF_LARGE=') and raw.endswith(';')
    data=json.loads(raw[len('window.MUSHAF_LARGE='):-1])
    assert data['source']=='18efc6e299a54d3ac36ec293f09dab634b3a4719'
    fontbytes=z.read('assets/quran-reading.ttf')
tt=TTFont(BytesIO(fontbytes))
face=hb.Face(fontbytes); font=hb.Font(face)
hb.ot_font_set_funcs(font)
upem=face.upem; font.scale=(upem,upem)
glyphset=tt.getGlyphSet(); names=tt.getGlyphOrder()
classes=tt['GDEF'].table.GlyphClassDef.classDefs if 'GDEF' in tt and tt['GDEF'].table.GlyphClassDef else {}
colors=source['palette']
def shape(word, level):
    b=hb.Buffer()
    b.add_codepoints(list(map(ord,word)))
    b.direction='rtl'; b.script='arab'; b.language='ar'
    b.cluster_level=level
    hb.shape(font,b)
    return [(i.codepoint,i.cluster,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
            for i,p in zip(b.glyph_infos,b.glyph_positions)]
def signature(rows):
    return [(g,xa,ya,xo,yo) for g,c,xa,ya,xo,yo in rows]
def targets_for(ref,word):
    targets={}
    for w,char,family,*occ in source['verses'][ref]:
        if w!=word:continue
        indexes=[i for i,c in enumerate(word) if c==char]
        assert indexes and (occ or len(indexes)==1), (ref,word,char)
        pos=indexes[(occ[0] if occ else 1)-1]
        assert pos not in targets and family in colors
        targets[pos]=family
    return targets

def render_word(ref,word,targets):
    a=shape(word,hb.BufferClusterLevel.MONOTONE_GRAPHEMES)
    b=shape(word,hb.BufferClusterLevel.CHARACTERS)
    unchanged=signature(a)==signature(b) and all(g!=0 for g,*_ in b)
    rows=b if unchanged else a
    group={c:[i for i,row in enumerate(rows) if row[1]==c] for c in set(r[1] for r in rows)}
    paint={}; checks=[]
    for offset,family in targets.items():
        char=word[offset]; indexes=group.get(offset,[])
        mark=unicodedata.category(char).startswith('M')
        outcome='separable'
        # In this printed edition the alif and its madd sign are explicitly
        # both deep red. The font may assign separate glyphs to the same
        # cluster; only accept the known two-glyph pair, NOT other clusters.
        composed=False
        base=offset if char=='ا' else offset-1 if char=='\u0653' else -1
        if (base>=0 and word[base:base+2]=='ا\u0653' and
                targets.get(base)==targets.get(base+1)==family):
            pair=group.get(base,[])
            pair_names={names[rows[i][0]] for i in pair}
            if (len(pair)==2 and pair_names=={'uni0653.small','uni0627.fina'}
                and (not group.get(base+1) or group.get(base+1)==pair)):
                indexes=pair;composed=True
        if not unchanged: outcome='shaping_changed_or_missing_glyph'
        elif not indexes: outcome='consumed_by_cluster_or_ligature'
        elif mark and not composed and any(classes.get(names[rows[i][0]],0)!=3 for i in indexes): outcome='mark_not_independent'
        elif not mark and not composed and any(classes.get(names[rows[i][0]],0) in (2,3) for i in indexes): outcome='mixed_ligature_or_mark'
        elif any(i in paint and paint[i]!=family for i in indexes): outcome='overlapping_target'
        if outcome=='separable':
            for i in indexes:paint[i]=family
        checks.append({'ref':ref,'word':word,'offset':offset,'codepoint':f'U+{ord(char):04X}',
                       'family':family,'mark':mark,'result':outcome,
                       'glyphs':[names[rows[i][0]] for i in indexes]})
    # Whole word remains uncolored if ANY target is unresolved.
    if any(x['result']!='separable' for x in checks):paint={}
    x=y=0; paths=[]; bounds=[]
    for i,(g,c,xa,ya,xo,yo) in enumerate(rows):
        glyph=glyphset[names[g]]
        pen=SVGPathPen(glyphset);glyph.draw(pen)
        bp=BoundsPen(glyphset);glyph.draw(bp)
        dx,dy=x+xo,y+yo
        if bp.bounds:
            l,bot,r,top=bp.bounds
            bounds.append((l+dx,bot+dy,r+dx,top+dy))
        d=pen.getCommands()
        if d:paths.append(f'<path d="{d}" transform="translate({dx} {-dy}) scale(1 -1)" fill="{colors.get(paint.get(i),"#171b19")}"/>')
        x+=xa;y+=ya
    left=min([0]+[v[0] for v in bounds]);right=max([x]+[v[2] for v in bounds])
    # A common baseline, and explicitly check any ink that exceeds it.
    top=tt['hhea'].ascent;bottom=tt['hhea'].descent
    # Never clip ink extending beyond the normal metrics.
    top=max([top]+[v[3] for v in bounds]);bottom=min([bottom]+[v[1] for v in bounds])
    width=max(right-left,1);height=top-bottom
    svg=(f'<svg role="img" aria-label="{escape(word,quote=True)}" viewBox="{left} {-top} {width} {height}" '
         f'style="width:{width/upem:.6f}em;height:{height/upem:.6f}em" xmlns="http://www.w3.org/2000/svg">'
         +''.join(paths)+'</svg>')
    return svg, checks, unchanged

class Trace(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.stack=[];self.chars=[];self.colors=[]
    def handle_starttag(self,tag,attrs):
        assert tag=='span';self.stack.append(dict(attrs).get('style','').removeprefix('color:').lower())
    def handle_endtag(self,tag):
        assert tag=='span' and self.stack;self.stack.pop()
    def handle_data(self,s):
        for c in s:
            if c=='\u200d':continue
            self.chars.append(c);self.colors.append(self.stack[-1] if self.stack else '')
allchecks=[]; allwords=0;shape_ok=0; verses=[];comparison=[]
for ref,groups in source['verses'].items():
    text=data['verses'][ref][0]
    words=text.split()
    assert all(words.count(g[0])==1 for g in groups)
    trace=Trace();trace.feed(data['verses'][ref][1]);trace.close()
    assert not trace.stack and ''.join(trace.chars)==text
    for m in re.finditer(r'\S+',text):
        for offset,family in targets_for(ref,m.group()).items():
            actual=trace.colors[m.start()+offset];expected=colors[family].lower()
            comparison.append({'ref':ref,'word':m.group(),'offset':offset,'expected':expected,'existing':actual or None,'outcome':'match' if actual==expected else 'different' if actual else 'missing'})
    parts=[]
    for word in words:
        svg,checks,ok=render_word(ref,word,targets_for(ref,word))
        allchecks.extend(checks);allwords+=1;shape_ok+=int(ok)
        parts.append(svg)
    verses.append('<div class="ayah" aria-label="'+escape(text,quote=True)+'">'+''.join(parts)+'<small>﴿'+ref.split(':')[1]+'﴾</small></div>')
assert len(verses)==22 and len(allchecks)==len(comparison)==62
counts=dict(Counter(c['result'] for c in allchecks))
report={'status':'review_only','font_sha256':sha256(fontbytes).hexdigest(),'source_pdf_sha256':source['source']['pdf_sha256'],
        'ayahs':len(verses),'words':allwords,'identical_shaping_words':shape_ok,'targets':len(allchecks),
        'results':counts,'details':allchecks,'existing_palette_comparison':dict(Counter(c['outcome'] for c in comparison)),'comparison_details':comparison,'production_approved':False,'full_quran_mapping':'not completed'}
(output/'dar-pdf-glyph-proof.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
html='''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>مصحف بشير — مراجعة التلوين</title>
<style>body{margin:16px auto;max-width:740px;padding:0 12px;background:#fffdf5;color:#171b19;font:16px system-ui}.ayah{font-size:38px;display:flex;flex-wrap:wrap;gap:0 .19em;align-items:center;padding:8px 0;border-bottom:1px solid #ddd}.ayah svg{flex:none;max-width:100%}small{color:#8c692f;font-size:16px}button{font:inherit;padding:8px}body.plain path{fill:#171b19}</style>
<h1>مصحف بشير — عينة مراجعة الفاتحة والإخلاص والفلق والناس</h1><p>ليست نسخة معتمدة للتلاوة. الألوان من ملاحظات ملف مصحف دار المعرفة الذي اختاره صاحب المشروع، وهي مواضع مختارة غير شاملة. الكلمات التي لا يمكن فصل ألوانها تقنيًا بقيت سوداء. مراجعة التجويد البشرية لم تكتمل.</p>
<button onclick="document.body.classList.toggle('plain')">إظهار / إخفاء الألوان</button><main>'''+''.join(verses)+'</main></html>'
(output/'dar-pdf-glyph-review.html').write_text(html,encoding='utf8')
print('Dar PDF glyph proof:',json.dumps({k:v for k,v in report.items() if k not in ('details','comparison_details')},ensure_ascii=False))
for c in allchecks:
    if c['result']!='separable' or c['mark']:
        print(c['ref'],c['codepoint'],c['result'],c['glyphs'])
