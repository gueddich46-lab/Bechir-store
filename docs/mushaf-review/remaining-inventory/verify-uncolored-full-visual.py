"""Validate the complete manual visual inventory against the earlier audit.
Usage: python verify-uncolored-full-visual.py uncolored-context-review.json > uncolored-full-visual-review.json
Page/line values and colors are manual observations, not automatic image recognition.
Line numbering includes surah title and basmala rows when present.
"""
import json, sys
from collections import Counter
prior=json.load(open(sys.argv[1]))
# Repeated verses are distinguished by inventory order and candidate offsets.
# The rows below are in the identical order as the previously unreviewed inventory.
manual=[
('2:256',42,13),('3:69',58,13),('3:122',66,1),('3:194',75,14),
('4:20',81,1),('4:89',92,7),('4:113',96,12),('5:89',122,11),
('5:110',126,3),('6:94',139,15),('7:44',156,2),('8:42',182,6),
('8:56',184,6),('9:1',187,2),('9:4',187,8),('9:5',187,11),
('9:7',188,2),('9:117',205,12),('10:89',219,1),('11:30',225,3),
('11:34',225,10),('12:32',239,4),('12:47',241,6),
('12:51',241,12),('12:51',241,14),('14:22',258,7),
('16:91',277,8),('16:94',278,2),('17:8',283,1),('17:74',289,13),
('18:36',298,2),('18:51',299,11),('18:79',302,7),('19:33',307,9),
('20:86',317,13),('26:22',368,3),('27:23',379,1),('27:24',379,2),
('29:35',400,9),('29:38',400,13),('33:13',419,10),('37:56',448,3),
('40:8',468,1),('41:21',479,1),('43:24',491,3),('43:39',492,7),
('54:15',529,7),('61:5',551,14),('61:14',552,14),('61:14',552,15),
('74:14',575,14),('109:4',603,4)]
pending=[row for row in prior['rows'] if 'visual' not in row]
assert len(pending)==len(manual)==52
assert prior['reviewApproved'] is False
for row,(ref,page,line) in zip(pending,manual,strict=True):
    assert row['ref']==ref and row['group']=='different-letter-idgham-pattern'
    assert len(row['candidate'])==1 and row['candidate'][0][2]=='#a5a3a4'
    assert 1<=line<=15 and 1<=page<=604
    row['visual']={'printedPage':page,'pdfPage':page+9,'line':line,'observedFamily':'gray'}
    row['visualBatch']='second-52'
rows=prior['rows']
assert len(rows)==66 and all('visual' in r for r in rows)
assert len({(r['ref'],r['rule'],tuple(c[0] for c in r['candidate'])) for r in rows})==66
counts=Counter(r['visual']['observedFamily'] for r in rows)
assert counts=={'gray':58,'red':7,'black':1}
prior.update(scope='Manual visual comparison of all 66 inventory spans to the pinned scanned reference, in two batches (14 + 52). Seven red observations include two overlapping annotations on the same qaf. Color-family observation and exact text offset validation only; no scholarly approval, no engine or release modifications.',visualSampleCount=66,visualFamilyCounts=counts,sourcePreviousVisualCommit='3c2fdd8225953418e590bdbea90ef58060f693ed',remainingUnobservedSpans=0)
print(json.dumps(prior,ensure_ascii=False,indent=2))
