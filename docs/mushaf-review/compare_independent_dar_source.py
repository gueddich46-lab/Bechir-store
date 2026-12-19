#!/usr/bin/env python3
"""Audit an independent 2017 Tanzil-offset dataset against the chosen PDF.
Never transfer offsets across an unverified word. Do not emit a new Quran or
treat old annotations as an authoritative source of all Dar al-Maarifa rules.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter, defaultdict
import json,re,sys,unicodedata
folder,out=map(Path,sys.argv[1:])
old_bytes=(folder/'old-uthmani.txt').read_bytes()
old={}
for line in old_bytes.decode('utf-8-sig').splitlines():
    if not line or line.startswith('#'):continue
    parts=line.split('|',2)
    assert len(parts)==3 and parts[0].isdigit() and parts[1].isdigit(),'Unexpected original Tanzil text format'
    key=parts[0]+':'+parts[1];assert key not in old;old[key]=parts[2]
ann_bytes=(folder/'older-annotations.json').read_bytes()
ann=json.loads(ann_bytes); annotations={f"{r['surah']}:{r['ayah']}":r['annotations'] for r in ann}
modern=json.loads((folder/'modern-hafs.json').read_text(encoding='utf8'))['ayahs']
assert len(old)==len(annotations)==len(modern)==6236 and set(old)==set(annotations)==set(modern)
# Candidate family crosswalk, NOT a production scheme. Idgham with ghunnah
# and iqlab may contain two colors; leave these unmapped rather than assume.
family={'hamzat_wasl':'silent','lam_shamsiyyah':'silent','silent':'silent',
        'madd_2':'madd2','madd_246':'maddJaiz','madd_6':'maddLazim',
        'madd_muttasil':'maddWajib','madd_munfasil':'maddWajib',
        'qalqalah':'qalqalah','ghunnah':'ghunnah','ikhfa':'ghunnah','ikhfa_shafawi':'ghunnah',
        'idghaam_no_ghunnah':'silent'}
# Do not normalize or strip characters to force a match. Only compare words
# that occupy the same position in verses with identical word counts and
# identical base-letter skeletons. Every matched word must be byte-for-byte equal.
def skeleton(s):
    return ''.join(c for c in s if unicodedata.category(c).startswith('L'))
total=Counter();rules=Counter();aligned_rules=Counter();sample_result=Counter();examples=[]
sample=json.loads(Path(__file__).with_name('dar_pdf_color_observations.json').read_text(encoding='utf8'))
for ref,src in old.items():
    dst=modern[ref];a=list(re.finditer(r'\S+',src));b=list(re.finditer(r'\S+',dst))
    all_rules=defaultdict(set)
    for r in annotations[ref]:
        lo,hi,name=r['start'],r['end'],r['rule']
        assert isinstance(lo,int) and isinstance(hi,int) and 0<=lo<hi<=len(src),ref
        rules[name]+=1
        for i in range(lo,hi):all_rules[i].add(name)
    total['ayahs']+=1
    total['exact_ayahs']+=int(src==dst)
    posmap={}
    if len(a)==len(b) and all(skeleton(x.group())==skeleton(y.group()) for x,y in zip(a,b)):
        total['same_skeleton_and_word_count_ayahs']+=1
        for x,y in zip(a,b):
            total['words_in_comparable_ayahs']+=1
            if x.group()!=y.group():continue
            total['identical_words']+=1
            for i in range(len(x.group())):posmap[y.start()+i]=x.start()+i
    mapped_old=set(posmap.values())
    for r in annotations[ref]:
        if all(i in mapped_old for i in range(r['start'],r['end'])):aligned_rules[r['rule']]+=1
    for word,char,color,*occ in sample['verses'].get(ref,[]):
        ms=[m for m in b if m.group()==word];assert len(ms)==1
        indexes=[i for i,c in enumerate(word) if c==char]
        i=ms[0].start()+indexes[(occ[0] if occ else 1)-1]
        if i not in posmap:result='not_exactly_aligned';actual=[]
        else:
            actual=sorted(all_rules[posmap[i]])
            fs={family[x] for x in actual if x in family}
            if color in fs:result='same_candidate_family'
            elif not actual:result='no_annotation'
            elif not fs:result='rule_needs_crosswalk'
            else:result='different_candidate_family'
        sample_result[result]+=1
        examples.append({'ref':ref,'target_offset':i,'printed_family':color,'older_rules':actual,'result':result})
assert total['ayahs']==6236 and sum(sample_result.values())==62
report={'status':'comparison_only','source_revision':'496f71cd191da00fa2a37ded79dbbddb033bb0ad',
        'older_text_sha256':sha256(old_bytes).hexdigest(),'older_annotations_sha256':sha256(ann_bytes).hexdigest(),
        'totals':dict(total),'rule_counts':dict(rules),'exactly_aligned_rule_counts':dict(aligned_rules),
        'printed_sample_comparison':dict(sample_result),'sample_details':examples,
        'production_approved':False,'note':'Older project not maintained; data license CC BY 4.0; original Tanzil text separately licensed. No source text or new annotations redistributed.'}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Independent source comparison:',json.dumps({k:v for k,v in report.items() if k!='sample_details'},ensure_ascii=False))
