"""Generate a non-authoritative audit of suppressed uncolored spans.
Usage: python verify-uncolored-context.py INVENTORY PINNED_EDITION > REPORT
Visual samples are manually recorded, not inferred by this script.
"""
import sys, json, re
from collections import Counter
inventory=json.load(open(sys.argv[1]))
ayahs=json.load(open(sys.argv[2]))['ayahs']
pairs={'32':('د','ت'), '33':('ذ','ظ'), '34':('ت','ط'), '35':('ت','د'), '36':('ب','م'), '37':('ث','ذ')}
samples={'2:233':(37,14),'4:64':(88,11),'3:72':(59,2),'7:189':(175,5),'11:42':(226,9),'7:176':(173,12)}
rows=[]
counts=Counter()
targets=set()
for row in inventory['rows']:
    ref,rule=row['ref'],row['rule']
    verse=ayahs[ref]
    assert all(x is None for x in row['current'])
    for offset,char,color in row['candidate']:
        assert verse[offset]==char
        targets.add((ref,offset))
    result={'ref':ref,'rule':rule,'word':row['word'],'candidate':row['candidate']}
    if rule.startswith('mutamathilain-idgham-kamil.'):
        a,b=pairs[rule.split('.')[-1]]
        offset,char,color=row['candidate'][0]
        assert len(row['candidate'])==1 and char==a and color=='#a5a3a4'
        assert a!=b and re.match(a+r'[ۚۖۗ]? *'+b+r'ّ',verse[offset:])
        counts[a+'→'+b]+=1
        result.update(group='different-letter-idgham-pattern',pair=a+'→'+b,disposition='review-rule-classification-and-color')
        if ref in samples:
            page,line=samples[ref]
            result.update(visual={'printedPage':page,'pdfPage':page+9,'line':line,'observedFamily':'gray'})
    elif rule=='madd-lazim-harfi.1':
        assert ref in ('19:1','42:2') and len(row['candidate'])==2
        assert row['candidate'][1][1]=='ٓ'
        page=305 if ref=='19:1' else 483
        counts['opening-letter-madd']+=1
        result.update(group='opening-letter-madd',disposition='review-exception-and-madd-classification',visual={'printedPage':page,'pdfPage':page+9,'line':3,'observedFamily':'red'})
    elif rule=='qalqalah-kubra.1':
        assert ref=='42:2' and row['candidate'][0][1]=='ق'
        counts['opening-letter-overlap']+=1
        result.update(group='opening-letter-overlap',disposition='do-not-overlay-blue-without-review',visual={'printedPage':483,'pdfPage':492,'line':3,'observedFamily':'red'})
    elif rule=='madd-silah-sughra.1':
        assert ref=='104:3' and row['candidate'][0][1]=='ۥ'
        counts['verse-final-silah']+=1
        result.update(group='verse-final-silah',disposition='retain-uncolored-pending-review',visual={'printedPage':601,'pdfPage':610,'line':8,'observedFamily':'black'})
    else: raise AssertionError(rule)
    rows.append(result)
assert counts=={'د→ت':45,'ذ→ظ':2,'ت→ط':7,'ت→د':2,'ب→م':1,'ث→ذ':1,'opening-letter-madd':6,'opening-letter-overlap':1,'verse-final-silah':1}
assert len(rows)==66 and len(targets)==71
print(json.dumps({'reviewApproved':False,'sourceInventoryCommit':'f57eb703c6fd52324fa08ca28f4e1269c4c94e9b','engineRevision':'18efc6e299a54d3ac36ec293f09dab634b3a4719','pdfSha256':'af68e20caa6282d0e2af2c05f5fd821c618be344eb1b6ab70efd5c9c1b9406d6','scope':'Mechanical checks of all 66 suppressed uncolored spans. Manual PDF observations for six different-letter patterns and all eight special spans only. Color family observations are not tajweed approval. No engine changes.','counts':counts,'uniqueTargetOffsets':len(targets),'visualSampleCount':sum('visual' in r for r in rows),'rows':rows},ensure_ascii=False,indent=2))
