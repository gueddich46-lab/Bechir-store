#!/usr/bin/env python3
"""Review-only test of glyph-level paint plans, not a device-rendering or religious approval."""
import collections, hashlib, json, re, sys, unicodedata
from pathlib import Path
from zipfile import ZipFile
from html.parser import HTMLParser
from io import BytesIO
import uharfbuzz as hb
from fontTools.ttLib import TTFont

apk, candidate_file, report_file, output_file = map(Path, sys.argv[1:])
with ZipFile(apk) as z:
    raw=z.read('assets/large-reader-data.js').decode().strip()
    assert raw.startswith('window.MUSHAF_LARGE=') and raw.endswith(';')
    original=json.loads(raw[len('window.MUSHAF_LARGE='):-1])
    fontbytes=z.read('assets/quran-reading.ttf')
font_hash=hashlib.sha256(fontbytes).hexdigest()
assert font_hash=='794bac8dc9e83d1d620bc471ea694f5f31d0965ce8006490a79dfc51a2d283b3'
candidate=json.loads(candidate_file.read_text())
proposal=json.loads(report_file.read_text())
assert original['source']==candidate['source']==proposal['engineRevision']=='18efc6e299a54d3ac36ec293f09dab634b3a4719'
assert not proposal['reviewApproved'] and not proposal['publicationApproved']
assert len(original['verses'])==len(candidate['verses'])==6236
assert original['verses'].keys()==candidate['verses'].keys()
face=hb.Face(fontbytes);font=hb.Font(face);hb.ot_font_set_funcs(font);font.scale=(face.upem,face.upem)
tt=TTFont(BytesIO(fontbytes));names=tt.getGlyphOrder();cmap=tt.getBestCmap()
gdef=tt['GDEF'].table.GlyphClassDef.classDefs
palette={'#9a1040','#ff1f3a','#ff7a1a','#e8b830','#a5a3a4','#5e996e','#264f86','#12a8f0'}
class Trace(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.stack=[];self.chars=[];self.colors=[]
    def handle_starttag(self,tag,attrs):
        assert tag=='span' and not self.stack
        color=dict(attrs)['style'].removeprefix('color:').lower();assert color in palette
        self.stack.append(color)
    def handle_endtag(self,tag):
        assert tag=='span' and self.stack;self.stack.pop()
    def handle_data(self,s):
        for c in s:
            if c!='\u200d':self.chars.append(c);self.colors.append(self.stack[-1] if self.stack else None)

def shape(word,level):
    b=hb.Buffer();b.add_codepoints(list(map(ord,word)));b.direction='rtl';b.script='arab';b.language='ar';b.cluster_level=level
    hb.shape(font,b)
    return [(i.codepoint,i.cluster,p.x_advance,p.y_advance,p.x_offset,p.y_offset) for i,p in zip(b.glyph_infos,b.glyph_positions)]

def sig(rows):return [(g,xa,ya,xo,yo) for g,c,xa,ya,xo,yo in rows]
def assign(word,start,end,glyphs,colors):
    # Uniform source clusters are safe for whole-glyph paint. Mixed clusters
    # need an independent cmap/GDEF identification of every character.
    if len(set(colors[start:end]))==1:
        return [colors[start]]*len(glyphs),'uniform'
    if len(glyphs)!=end-start:return None,'mixed_ligature_or_reordering'
    out=[];used=set()
    for g in glyphs:
        name=names[g];cls=gdef.get(name,0)
        if cls not in (1,3):return None,'unknown_gdef_class'
        matched=[]
        for i in range(start,end):
            nominal=cmap.get(ord(word[i]));mark=unicodedata.category(word[i]).startswith('M')
            if nominal and (cls==3)==mark and (name==nominal or name.startswith(nominal+'.')):matched.append(i)
        if len(matched)!=1 or matched[0] in used:return None,'ambiguous_glyph_identity'
        used.add(matched[0]);out.append(colors[matched[0]])
    if used!=set(range(start,end)):return None,'unmapped_character'
    return out,'mixed_identified'
byref=collections.defaultdict(dict)
for t in proposal['proposedTargets']:
    assert t['offset'] not in byref[t['ref']]
    assert t['color'] in ('#a5a3a4','#9a1040')
    byref[t['ref']][t['offset']]=t
assert sum(map(len,byref.values()))==66 and len(byref)==58
counts=collections.Counter();details=[];seen=set()
for ref,(plain,html) in candidate['verses'].items():
    assert plain==original['verses'][ref][0],ref
    trace=Trace();trace.feed(html);trace.close();assert not trace.stack and ''.join(trace.chars)==plain
    patched=trace.colors.copy()
    for i,t in byref.get(ref,{}).items():
        assert plain[i]==t['char'] and patched[i] is None,(ref,i)
        patched[i]=t['color']
    counts['verses']+=1
    if ref not in byref:continue
    counts['affectedVerses']+=1
    for m in re.finditer(r'\S+',plain):
        targets={i for i in byref[ref] if m.start()<=i<m.end()}
        if not targets:continue
        word=m.group();base_colors=trace.colors[m.start():m.end()];next_colors=patched[m.start():m.end()]
        normal=shape(word,hb.BufferClusterLevel.MONOTONE_GRAPHEMES);detailed=shape(word,hb.BufferClusterLevel.CHARACTERS)
        assert sig(normal)==sig(detailed) and all(g!=0 for g,*_ in detailed),(ref,word)
        starts=sorted({r[1] for r in detailed});assert starts[0]==0
        counts['affectedWords']+=1
        for s,e in zip(starts,starts[1:]+[len(word)]):
            hits=targets&set(range(m.start()+s,m.start()+e))
            if not hits:continue
            glyphs=[g for g,c,*_ in detailed if c==s]
            old,method_old=assign(word,s,e,glyphs,base_colors)
            new,method_new=assign(word,s,e,glyphs,next_colors)
            status='paint_plan_verified' if old is not None and new is not None else 'needs_separate_outline_proof'
            # For verified paint plans, reused geometry is literally the same
            # tuple (gid, advances, offsets) with fill only changed.
            if status=='paint_plan_verified':
                assert len(old)==len(new)==len(glyphs)
                rows=[r for r in detailed if r[1]==s]
                old_plan=[(r,c) for r,c in zip(rows,old)]
                new_plan=[(r,c) for r,c in zip(rows,new)]
                assert [r for r,c in old_plan]==[r for r,c in new_plan]
                # All newly painted glyphs used to be uncolored.
                assert all(a==b or (a is None and b in ('#a5a3a4','#9a1040')) for a,b in zip(old,new))
            counts[status]+=len(hits);counts['affectedClusters']+=1
            seen.update((ref,i) for i in hits)
            details.append(dict(ref=ref,word=word,start=m.start()+s,end=m.start()+e,targets=sorted(hits),glyph_names=[names[g] for g in glyphs],originalColors=base_colors[s:e],proposedColors=next_colors[s:e],methodBefore=method_old,methodAfter=method_new,status=status))
assert counts['verses']==6236 and len(seen)==66 and counts['affectedVerses']==58
assert counts['paint_plan_verified']+counts['needs_separate_outline_proof']==66
result=dict(reviewApproved=False,publicationApproved=False,fontSha256=font_hash,counts=dict(counts),sameGlyphIdsAndPositions=True,details=details,limitations=['Verified paint plans reuse exact original HarfBuzz glyph IDs and positions; no Android or browser rendering performed.','Unresolved mixed clusters must not be painted without additional proof.','No expert Tajweed review or release approval.'])
output_file.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='details'},ensure_ascii=False))
