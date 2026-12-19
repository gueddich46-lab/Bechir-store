#!/usr/bin/env python3
"""Full-text feasibility audit of the existing reviewed-subset Dar palette.
Counts whether its currently assigned colors can be applied to the actual
font's glyph clusters without changing any glyph or position. This does NOT
establish Tajweed accuracy, validate omitted rules, or certify publication.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from io import BytesIO
from fontTools.ttLib import TTFont
import unicodedata
from zipfile import ZipFile
import json, re, sys
import uharfbuzz as hb

apk, out=map(Path,sys.argv[1:])
with ZipFile(apk) as z:
    raw=z.read('assets/large-reader-data.js').decode().strip()
    assert raw.startswith('window.MUSHAF_LARGE=') and raw.endswith(';')
    data=json.loads(raw[len('window.MUSHAF_LARGE='):-1])
    assert data['source']=='18efc6e299a54d3ac36ec293f09dab634b3a4719'
    fontbytes=z.read('assets/quran-reading.ttf')
assert len(data['verses'])==6236
face=hb.Face(fontbytes);font=hb.Font(face);hb.ot_font_set_funcs(font)
font.scale=(face.upem,face.upem)
tt=TTFont(BytesIO(fontbytes));names=tt.getGlyphOrder()
cmap=tt.getBestCmap()
classes=tt['GDEF'].table.GlyphClassDef.classDefs if 'GDEF' in tt and tt['GDEF'].table.GlyphClassDef else {}
assert sha256(fontbytes).hexdigest()=='794bac8dc9e83d1d620bc471ea694f5f31d0965ce8006490a79dfc51a2d283b3'
palette={'#9a1040','#ff1f3a','#ff7a1a','#e8b830','#a5a3a4','#5e996e','#264f86','#12a8f0'}
class Trace(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.stack=[];self.chars=[];self.attrs=[]
    def handle_starttag(self,tag,attrs):
        assert tag=='span'
        a=dict(attrs);color=a.get('style','').removeprefix('color:').lower()
        assert color in palette and a.get('data-rule')
        self.stack.append((color,a['data-rule']))
    def handle_endtag(self,tag):
        assert tag=='span' and self.stack;self.stack.pop()
    def handle_data(self,s):
        for c in s:
            if c=='\u200d':continue
            self.chars.append(c);self.attrs.append(self.stack[-1] if self.stack else ('',''))

def shape(word,level):
    b=hb.Buffer();b.add_codepoints(list(map(ord,word)));b.direction='rtl';b.script='arab';b.language='ar'
    b.cluster_level=level;hb.shape(font,b)
    return tuple((i.codepoint,i.cluster,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
                 for i,p in zip(b.glyph_infos,b.glyph_positions))
def signature(rows):
    return tuple((g,xa,ya,xo,yo) for g,c,xa,ya,xo,yo in rows)
@lru_cache(maxsize=16384)
def groups(word):
    normal=shape(word,hb.BufferClusterLevel.MONOTONE_GRAPHEMES)
    detailed=shape(word,hb.BufferClusterLevel.CHARACTERS)
    if signature(normal)!=signature(detailed):return 'shaping_changed',()
    if not detailed or any(g==0 for g,*_ in detailed):return 'missing_glyph',()
    starts=sorted({r[1] for r in detailed})
    if not starts or starts[0]!=0 or any(c<0 or c>=len(word) for c in starts):return 'ambiguous_cluster',()
    return 'ok',tuple((start,end,tuple(r[0] for r in detailed if r[1]==start)) for start,end in zip(starts,starts[1:]+[len(word)]))

def identify_reordered(word,attrs,start,end,glyph_ids):
    # The audit found precisely two single-mark cases where the interval
    # also contains an uncolored alif. HarfBuzz may reorder alif's glyph
    # into a different cluster. Prove both marks and alifs independently.
    if word[start:end] not in ('\u08f0ا','\u06e2ا') or len(glyph_ids)!=1:return None
    char=word[start];name=names[glyph_ids[0]]
    if name!=cmap.get(ord(char)) or classes.get(name)!=3:return None
    if not attrs[start][0] or attrs[start+1][0] or word.count(char)!=1:return None
    rows=shape(word,hb.BufferClusterLevel.CHARACTERS)
    ids=[g for g,c,*_ in rows]
    if ids.count(glyph_ids[0])!=1:return None
    alif_nominal=cmap.get(0x627)
    if not alif_nominal:return None
    alif_glyphs=[g for g in ids if names[g]==alif_nominal or names[g].startswith(alif_nominal+'.')]
    positions=[i for i,c in enumerate(word) if c=='ا']
    if len(alif_glyphs)!=len(positions) or any(attrs[i][0] for i in positions):return None
    if any(classes.get(names[g],0)!=1 for g in alif_glyphs):return None
    # Exact mark identity; all alifs in the word are independently drawn
    # and uncolored, so no arbitrary cluster-to-letter assignment is needed.
    return {'mark_glyph_id':glyph_ids[0],'mark_glyph_name':name,
            'mark_source_offset':start,'independent_alif_glyph_names':[names[g] for g in alif_glyphs],
            'all_alifs_uncolored':True}
def component_inventory():
    result={}
    for name in ('uni064F06E2','uni065006ED','uni064E06E2'):
        if name not in names:continue
        row={'gdef_class':classes.get(name,0),'outline_table':'glyf' if 'glyf' in tt else 'other'}
        if 'glyf' in tt:
            glyph=tt['glyf'][name]
            row['is_composite']=glyph.isComposite()
            if glyph.isComposite():
                row['components']=[{'name':c.getComponentInfo()[0],'transform':c.getComponentInfo()[1]} for c in glyph.components]
        result[name]=row
    return result

def identify_mixed(word,attrs,start,end,glyph_ids):
    """Conservative 1-to-1 identity proof for this exact pinned font.
    Nominal/derived OpenType glyph names must be anchored to the cmap,
    and GDEF must distinguish base letters from combining marks.
    Never color a mixed cluster if any character is consumed by a ligature.
    """
    offsets=list(range(start,end));chosen={};used=set()
    if len(glyph_ids)!=len(offsets):return None
    for g in glyph_ids:
        name=names[g];cls=classes.get(name,0)
        if cls not in (1,3):return None
        candidates=[]
        for i in offsets:
            char=word[i];nominal=cmap.get(ord(char));mark=unicodedata.category(char).startswith('M')
            if not nominal or (cls==3)!=mark:continue
            # Only the cmap's exact nominal glyph or its explicitly named
            # contextual variant is accepted. Do not infer by shape/position.
            if name==nominal or name.startswith(nominal+'.'):
                candidates.append(i)
        if len(candidates)!=1:return None
        i=candidates[0]
        if i in used:return None
        chosen[i]={'glyph_id':g,'glyph_name':name,'nominal':cmap[ord(word[i])],'gdef_class':cls,'color':attrs[i][0] or None}
        used.add(i)
    if used!=set(offsets):return None
    return chosen
tot=Counter();by_color=defaultdict(Counter);by_rule=defaultdict(Counter);examples=defaultdict(list)
ayah_flags=Counter();surahs=defaultdict(Counter);mixed_patterns=Counter();recovered=[];unresolved=[]
for ref,(plain,markup) in data['verses'].items():
    trace=Trace();trace.feed(markup);trace.close()
    assert not trace.stack and ''.join(trace.chars)==plain,ref
    tot['ayahs']+=1
    partial=False;has_color=False
    for m in re.finditer(r'\S+',plain):
        word=m.group();attrs=trace.attrs[m.start():m.end()];tot['words']+=1
        if not any(c for c,r in attrs):continue
        has_color=True;tot['colored_words']+=1
        status,intervals=groups(word);flags={}
        if status!='ok':
            for i,(c,r) in enumerate(attrs):
                if c:flags[i]=status
        else:
            for start,end,glyph_ids in intervals:
                # All underlying codepoints must have the same intended color;
                # if different, do not paint any part of this cluster.
                colors={c for c,r in attrs[start:end]}
                result='cluster_uniform' if len(colors)==1 else 'mixed_color_cluster'
                if result=='mixed_color_cluster':
                    proof=identify_mixed(word,attrs,start,end,glyph_ids)
                    colored_count=sum(bool(c) for c,r in attrs[start:end])
                    tot['baseline_mixed_targets']+=colored_count
                    mixed_patterns[(tuple(f'U+{ord(c):04X}' for c in word[start:end]),tuple(names[g] for g in glyph_ids),bool(proof))]+=1
                    item={'ref':ref,'start_offset':m.start()+start,'end_offset':m.start()+end,
                          'codepoints':[f'U+{ord(c):04X}' for c in word[start:end]],
                          'glyph_names':[names[g] for g in glyph_ids],
                          'source_colors':[c or None for c,r in attrs[start:end]]}
                    reorder=identify_reordered(word,attrs,start,end,glyph_ids) if proof is None else None
                    if reorder is not None:
                        result='mixed_cluster_reordered_mark'
                        item['reordered_mark_proof']=reorder
                        recovered.append(item)
                    elif proof is not None:
                        result='mixed_cluster_identified'
                        item['glyph_assignment']=[dict(proof[i],ayah_offset=m.start()+i) for i in range(start,end)]
                        recovered.append(item)
                    else:unresolved.append(item)
                for i in range(start,end):
                    if attrs[i][0]:flags[i]=result
        assert len(flags)==sum(bool(c) for c,r in attrs)
        if all(k in ('cluster_uniform','mixed_cluster_identified','mixed_cluster_reordered_mark') for k in flags.values()):tot['fully_separable_colored_words']+=1
        else:tot['unresolved_colored_words']+=1;partial=True
        for i,result in flags.items():
            color,rule=attrs[i]
            tot['colored_codepoints']+=1;tot[result]+=1
            by_color[color][result]+=1;by_rule[rule][result]+=1
            surahs[ref.split(':')[0]][result]+=1
            if result not in ('cluster_uniform','mixed_cluster_identified') and len(examples[result])<40:
                examples[result].append({'ref':ref,'ayah_offset':m.start()+i,'codepoint':f'U+{ord(word[i]):04X}','rule':rule,'color':color})
    ayah_flags['has_existing_color' if has_color else 'no_existing_color']+=1
    if has_color:ayah_flags['contains_unresolved_cluster' if partial else 'all_existing_targets_cluster_uniform']+=1
assert tot['ayahs']==6236
assert tot['colored_codepoints']==64905 and tot['cluster_uniform']==64422 and tot['baseline_mixed_targets']==483
assert tot['mixed_cluster_identified']+tot['mixed_cluster_reordered_mark']+tot['mixed_color_cluster']==483
assert tot['colored_codepoints']==sum(v for k,v in tot.items() if k in ('cluster_uniform','mixed_cluster_identified','mixed_cluster_reordered_mark','mixed_color_cluster','ambiguous_cluster','missing_glyph','shaping_changed'))
report={'status':'technical_review_only','font_sha256':sha256(fontbytes).hexdigest(),'existing_source_revision':data['source'],
        'counts':dict(tot),'ayahs':dict(ayah_flags),'by_color':{k:dict(v) for k,v in by_color.items()},
        'by_rule':{k:dict(v) for k,v in by_rule.items()},'by_surah':{k:dict(v) for k,v in surahs.items()},
        'unresolved_examples':dict(examples),'mixed_cluster_patterns':[{'codepoints':k[0],'glyph_names':k[1],'identified':k[2],'occurrences':v} for k,v in mixed_patterns.most_common()],
        'font_composite_inventory':component_inventory(),'identified_mixed_clusters':recovered,'unresolved_mixed_clusters':unresolved,'approved_for_production':False,
        'limitations':['Only the existing stable-rendered subset is audited, not missing Tajweed rules.',
        'Uniform or identified cluster does not certify the correct Tajweed target or the source PDF color.',
        'Identified mixed clusters require visual validation of the glyph assignment before integration.',
        'No PDF images, Quran text, or rendered glyphs are output by this audit.']}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Font composite inventory:',json.dumps(report['font_composite_inventory'],ensure_ascii=False))
print('Full Quran glyph feasibility:',json.dumps({'counts':report['counts'],'ayahs':report['ayahs'],'by_color':report['by_color']},ensure_ascii=False))
