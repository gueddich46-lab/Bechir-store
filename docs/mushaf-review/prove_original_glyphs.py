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
import json, re, sys, unicodedata
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

apk, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)
source = json.loads(Path(__file__).with_name('fatiha_original_palette.json').read_text(encoding='utf8'))
assert not source['renderApproved']
with ZipFile(apk) as z:
    assert sha256(z.read('assets/pages/001.webp')).hexdigest()==source['source']['sha256']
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
colors={'blue':'#168fc2','pink':'#d36790'}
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
    groups=[g for g in source['verses'][ref] if g['word']==word]
    assert len(groups)<=1
    targets={}
    for group in groups:
        for char,family,*occ in group['targets']:
            indexes=[i for i,c in enumerate(word) if c==char]
            assert indexes and (occ or len(indexes)==1)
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
        if not unchanged: outcome='shaping_changed_or_missing_glyph'
        elif not indexes: outcome='consumed_by_cluster_or_ligature'
        elif mark and any(classes.get(names[rows[i][0]],0)!=3 for i in indexes): outcome='mark_not_independent'
        elif not mark and any(classes.get(names[rows[i][0]],0) in (2,3) for i in indexes): outcome='mixed_ligature_or_mark'
        elif any(i in paint for i in indexes): outcome='overlapping_target'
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
    assert all(v[1]>=bottom and v[3]<=top for v in bounds),f'Ink exceeds font vertical metrics: {ref}'
    width=max(right-left,1);height=top-bottom
    svg=(f'<svg role="img" aria-label="{escape(word,quote=True)}" viewBox="{left} {-top} {width} {height}" '
         f'style="width:{width/upem:.6f}em;height:{height/upem:.6f}em" xmlns="http://www.w3.org/2000/svg">'
         +''.join(paths)+'</svg>')
    return svg, checks, unchanged

allchecks=[]; allwords=0;shape_ok=0; verses=[]
for ref,groups in source['verses'].items():
    text=data['verses'][ref][0]
    words=text.split()
    assert all(words.count(g['word'])==1 for g in groups)
    parts=[]
    for word in words:
        svg,checks,ok=render_word(ref,word,targets_for(ref,word))
        allchecks.extend(checks);allwords+=1;shape_ok+=int(ok)
        parts.append(svg)
    verses.append('<div class="ayah" aria-label="'+escape(text,quote=True)+'">'+''.join(parts)+'<small>﴿'+ref.split(':')[1]+'﴾</small></div>')
assert len(verses)==7 and len(allchecks)==23
counts=dict(Counter(c['result'] for c in allchecks))
report={'status':'review_only','font_sha256':sha256(fontbytes).hexdigest(),'source_scan_sha256':source['source']['sha256'],
        'ayahs':len(verses),'words':allwords,'identical_shaping_words':shape_ok,'targets':23,
        'results':counts,'details':allchecks,'production_approved':False,'full_quran_mapping':'not completed'}
(output/'glyph-proof.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
html='''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>مصحف بشير — مراجعة التلوين</title>
<style>body{margin:16px auto;max-width:740px;padding:0 12px;background:#fffdf5;color:#171b19;font:16px system-ui}.ayah{font-size:38px;display:flex;flex-wrap:wrap;gap:0 .19em;align-items:center;padding:8px 0;border-bottom:1px solid #ddd}.ayah svg{flex:none;max-width:100%}small{color:#8c692f;font-size:16px}button{font:inherit;padding:8px}body.plain path{fill:#171b19}</style>
<h1>مصحف بشير — عينة مراجعة الفاتحة</h1><p>ليست نسخة معتمدة للتلاوة. الألوان من ملاحظات الصورة الأصلية. الكلمات التي لا يمكن فصل ألوانها تقنيًا بقيت سوداء. مراجعة التجويد البشرية لم تكتمل.</p>
<button onclick="document.body.classList.toggle('plain')">إظهار / إخفاء الألوان</button><main>'''+''.join(verses)+'</main></html>'
(output/'fatiha-glyph-review.html').write_text(html,encoding='utf8')
print('Glyph proof:',json.dumps({k:v for k,v in report.items() if k!='details'},ensure_ascii=False))
for c in allchecks:
    if c['result']!='separable' or c['mark']:
        print(c['ref'],c['codepoint'],c['result'],c['glyphs'])
