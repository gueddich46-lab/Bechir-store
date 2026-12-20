import json, re, collections, sys
from pathlib import Path
# Usage: python verify-overlap-context.py <inventory-directory> <pinned-edition-json>
edition=json.load(open(sys.argv[2]))['ayahs']
rows=[]
for path in sorted(Path(sys.argv[1]).glob('inventory-*.json')):
    doc=json.loads(path.read_text())
    if 'rows' not in doc: continue
    assert doc['reviewApproved'] is False
    for r in doc['rows']:
        proposed=[dict(zip(doc['candidateFields'],v)) for v in r['candidate']]
        current=[dict(offset=v[0],char=edition[r['ref']][v[0]],color=v[1],id=v[2]) if v else None for v in r['current']]
        rows.append(dict(ref=r['ref'],status=doc['status'],span=dict(ruleId=r['rule']),targets=proposed,current=current))
inventory={'rows':rows}
assert len(edition)==6236
counts=collections.Counter(); keys=set(); targets=set(); stop_marks=collections.Counter()
for row in inventory['rows']:
 status=row['status']
 if status not in ('overlapping-different-color','same-visible-color-unverified-label'): continue
 ref=row['ref']; plain=edition[ref]; proposed=row['targets']; displayed=row['current']
 assert len(proposed)==len(displayed)==2
 assert proposed[1]['offset']==proposed[0]['offset']+1
 a,b=proposed[0]['offset'],proposed[1]['offset']
 assert all(t['char']==plain[t['offset']] for t in proposed)
 assert all(c['offset']==t['offset'] and c['char']==t['char'] for c,t in zip(displayed,proposed))
 assert all(c['color']=='#ff1f3a' for c in displayed)
 rule=row['span']['ruleId']
 if status=='overlapping-different-color':
  assert rule in ('madd-silah-sughra.1','madd-silah-sughra.2')
  assert all(t['color']=='#e8b830' for t in proposed)
  assert all(c['id']=='madd-silah-kubra.1' for c in displayed)
  assert plain[a-2:b+1] in ('هُۥٓ','هِۦٓ')
  m=re.match(r'([ۖۗۚ]?)\s+[أإء]',plain[b+1:]);assert m,(ref,plain[b+1:])
  stop_marks[m.group(1) or 'none']+=1
  counts['silah_kubra_retains_red']+=1
 else:
  assert rule=='madd-muttasil.1'
  assert all(t['color']=='#ff1f3a' for t in proposed)
  assert all(c['id']=='madd-munfasil.5' for c in displayed)
  assert plain[a-2:b+1] in ('يَٰٓ','هَٰٓ')
  assert re.match(r'(?:[أؤ]|ـٔ)',plain[b+1:]),(ref,plain[b+1:])
  counts['munfasil_retains_red']+=1
 k=(ref,rule,a,b);assert k not in keys;keys.add(k)
 for t in proposed:targets.add((ref,t['offset']))
assert counts=={'silah_kubra_retains_red':321,'munfasil_retains_red':234},counts
assert len(keys)==555 and len(targets)==1110
print(json.dumps({'counts':counts,'uniqueTargetOffsets':len(targets),'silahStopMarkCounts':stop_marks,'reviewApproved':False},ensure_ascii=False,indent=2))
