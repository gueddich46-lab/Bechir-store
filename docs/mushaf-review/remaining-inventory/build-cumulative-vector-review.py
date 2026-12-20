#!/usr/bin/env python3
"""Review-only wrapper around the already tested scoped vector renderer.
No app source modification. Builds before/after previews, asserts geometry
identity throughout the full text, and retains only the new preview.
"""
import collections, hashlib, json, re, sys, tempfile
from pathlib import Path
builder,apk,scope_report,prior_candidate,proposal_file,geometry_file,out,report_file=map(Path,sys.argv[1:])
proposal=json.loads(proposal_file.read_text());geometry=json.loads(geometry_file.read_text())
assert not proposal['reviewApproved'] and not geometry['reviewApproved']
assert geometry['counts']['paint_plan_verified']==66 and geometry['sameGlyphIdsAndPositions']
assert all(x['methodBefore']==x['methodAfter']=='uniform' for x in geometry['details'])
targets=collections.defaultdict(dict)
for t in proposal['proposedTargets']:
    assert t['offset'] not in targets[t['ref']]
    targets[t['ref']][t['offset']]=t
assert sum(map(len,targets.values()))==66 and len(targets)==58
source=builder.read_text()
def replace(s,a,b):
    assert s.count(a)==1,a[:120]
    return s.replace(a,b,1)
# Do not carry the old printed-only opening overrides forward: the
# proposal independently enables four non-ayn spans, leaving both ayn
# occurrences unpainted and the qaf qalqalah annotation suppressed.
start=source.index('# Exact printed observations for the two suppressed isolated-letter openings.')
end=source.index('packed=[];pos=0',start)
source=source[:start]+'opening_overrides=[]\n'+source[end:]
start=source.index('        if ref in opening_observations:')
end=source.index('        page_verses.append',start)
source=source[:start]+source[end:]
source=replace(source,'        total_targets+=sum(bool(c) for c in t.colors)','''        for target_offset, target in new_targets.get(ref,{}).items():
            assert plain[target_offset]==target['char'] and t.colors[target_offset]==0,(ref,target_offset)
            t.colors[target_offset]=palette.index(target['color'])
            verified_targets.add((ref,target_offset))
        total_targets+=sum(bool(c) for c in t.colors)''')
source=replace(source,'assert total_targets==102143 and word_count==77631 and pos==6236 and used==set(proofs) and special_used==set(special)','assert total_targets==102529+sum(map(len,new_targets.values())) and word_count==77631 and pos==6236 and used==set(proofs) and special_used==set(special)')
source=replace(source,'assert len(overrides)==2 and len(opening_overrides)==2 and sum(x[\'colored_codepoints\'] for x in opening_overrides)==12','assert len(overrides)==2 and not opening_overrides and len(verified_targets)==sum(map(len,new_targets.values()))')
source=replace(source,'٦٠٤ صفحات للمراجعة التقنية للألوان الجديدة؛ ليست مصحفًا معتمدًا للتلاوة ولا تشمل تحققًا شرعيًا كاملًا. لا يوجد صوت في هذه المعاينة.','٦٠٤ صفحات — معاينة تراكمية للألوان المقترحة للمراجعة فقط، وليست مصحفًا معتمدًا للتلاوة. الحالات التجويدية المعلّقة غير معتمدة. لا يوجد صوت.')
compiled=compile(source,str(builder), 'exec')
def build(dest,new_targets):
    old=sys.argv[:]
    try:
        sys.argv=[str(builder),str(apk),str(scope_report),str(dest),str(prior_candidate)]
        exec(compiled,{'__name__':'__main__','__file__':str(builder),'new_targets':new_targets,'verified_targets':set()})
    finally:sys.argv=old
def payload(p):
    txt=p.read_text();m=re.search(r'<script type="application/json" id="data">(.*?)</script>',txt,re.S);assert m
    paths=dict(re.findall(r'<path id="g(\d+)" d="([^"]*)"/>',txt))
    return json.loads(m.group(1)),paths
out.parent.mkdir(parents=True,exist_ok=True);report_file.parent.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    before=Path(tmp)/'before.html'
    build(before,{})
    build(out,targets)
    a,pa=payload(before);b,pb=payload(out)
    assert a['upem']==b['upem'] and a['top']==b['top'] and a['bottom']==b['bottom']
    assert a['palette']==b['palette'] and pa==pb
    assert len(a['pages'])==len(b['pages'])==604
    counts=collections.Counter();changed_refs=set();changed_pages=set()
    for page,(ap,bp) in enumerate(zip(a['pages'],b['pages']),1):
        assert len(ap)==len(bp)
        for (ref,plain,ar),(r,text,br) in zip(ap,bp):
            assert (ref,plain)==(r,text) and len(ar)==len(br)
            counts['verses']+=1
            for (al,aw,ag),(bl,bw,bg) in zip(ar,br):
                assert (al,aw)==(bl,bw) and len(ag)==len(bg)
                counts['words']+=1
                for x,y in zip(ag,bg):
                    assert x[:3]==y[:3] and x[4:]==y[4:]
                    counts['glyphDraws']+=1
                    if x[3]==y[3]:continue
                    assert x[3]==0 and y[3] in (1,5) and ref in targets,(ref,x,y)
                    changed_refs.add(ref);changed_pages.add(page)
                    counts['newRedGlyphs' if y[3]==1 else 'newGrayGlyphs']+=1
    assert counts['verses']==6236 and counts['words']==77631 and changed_refs==set(targets)
    assert counts['newGrayGlyphs']>=58 and counts['newRedGlyphs']>=8
result={'reviewApproved':False,'publicationApproved':False,'fullTextAndVectorGeometryIdentical':True,'pages':604,'counts':dict(counts),'affectedVerses':len(changed_refs),'affectedPages':sorted(changed_pages),'proposedSourceTargets':66,'fontSha256':geometry['fontSha256'],'previewSha256':hashlib.sha256(out.read_bytes()).hexdigest(),'limitations':['Review-only vector reader, no APK or official publication. Both ayn spans remain uncolored; no blue qaf correction; verse-final silah remains uncolored. Existing verified lam-alif review overlays retained. Religious review and physical device validation are pending.']}
report_file.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result))
