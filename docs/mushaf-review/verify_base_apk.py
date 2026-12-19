#!/usr/bin/env python3
"""Read-only verification of the previously signed 1.3.0 APK, not certification of Tajweed."""
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json, re, sys
from html.parser import HTMLParser
from make_original_review import SafeSpans, make
from make_fatiha_palette_preview import make as make_fatiha_preview

PAGE=3
HASH='dbb52c99246ae7a6bf31e2c9e030af17ee032f8bfca9d8e30059e50853da7d50'
# (ref, exact source word, target code point, occurrence within word, observed ink, note).
# The page was inspected from the exact WebP, including an enlarged crop of its top 4 lines.
# Avoid inferring that a mark and its base letter must have the same colour.
SAMPLES=[
 ('2:6','إِنَّ','ن',1,'black','Noon body is black; its shadda above is pink.'),
 ('2:6','إِنَّ','ّ',1,'pink','Shadda above noon is pink.'),
 ('2:6','ٱلَّذِينَ','ٱ',1,'blue','Wasl alif in the scan is blue.'),
 ('2:6','كَفَرُواْ','ا',1,'blue','Final unpronounced alif in the scan is blue.'),
 ('2:6','سَوَآءٌ','ا',1,'black','Madd base alif is black.'),
 ('2:6','سَوَآءٌ','ٓ',1,'pink','Madd sign above the alif is pink.'),
 ('2:6','ءَأَنذَرۡتَهُمۡ','ن',1,'green','Noon body in this word is green.'),
 ('2:6','تُنذِرۡهُمۡ','ن',1,'green','Noon body in this word is green.'),
 ('2:7','أَبۡصَٰرِهِمۡ','ب',1,'black','Baa body is black.'),
 ('2:7','أَبۡصَٰرِهِمۡ','ۡ',1,'green','First sukun, above baa, is green.'),
 ('2:8','مَن','ن',1,'pink','Noon body before ya is pink.'),
 ('2:8','ءَامَنَّا','ّ',1,'pink','Shadda above noon is pink.'),
 ('2:8','هُم','م',1,'green','Meem before baa is green.')
]
FAMILY={
 '#9a1040':'deep-red','#ff1f3a':'red','#ff7a1a':'orange','#e8b830':'gold',
 '#a5a3a4':'grey','#5e996e':'green','#264f86':'dark-blue','#12a8f0':'blue'
}
class Trace(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.stack=[];self.chars=[];self.attributes=[]
 def handle_starttag(self,tag,attrs):
  if tag!='span':raise ValueError('Unexpected tag')
  self.stack.append(dict(attrs))
 def handle_endtag(self,tag):
  if tag!='span' or not self.stack:raise ValueError('Unexpected closing tag')
  self.stack.pop()
 def handle_data(self,s):
  for c in s:
   if c=='\u200d':continue
   self.chars.append(c)
   self.attributes.append(self.stack[-1] if self.stack else {})
def require(x,m):
 if not x:raise ValueError(m)
def audit(apk, out):
 with ZipFile(apk) as z:
  require(sha256(z.read('assets/pages/003.webp')).hexdigest()==HASH,'Original scan changed')
  data=z.read('assets/large-reader-data.js').decode().strip()
  require(data.startswith('window.MUSHAF_LARGE=') and data.endswith(';'),'Unexpected data wrapper')
  source=json.loads(data[len('window.MUSHAF_LARGE='):-1])
  require(source['source']=='18efc6e299a54d3ac36ec293f09dab634b3a4719','Unexpected renderer revision')
  results=[]
  for ref,word,target,occurrence,observed,note in SAMPLES:
   plain,html=source['verses'][ref]
   parser=Trace();parser.feed(html);parser.close()
   require(not parser.stack and ''.join(parser.chars)==plain,'Text changed '+ref)
   words=list(re.finditer(r'\S+',plain));matching=[m for m in words if m.group()==word]
   require(len(matching)==1,'Ambiguous exact word '+ref+' '+word)
   offsets=[i for i,c in enumerate(word) if c==target]
   require(len(offsets)>=occurrence,'Target absent '+ref)
   i=matching[0].start()+offsets[occurrence-1];attr=parser.attributes[i]
   style=attr.get('style','')
   hex_=style.removeprefix('color:').lower() if style else None
   require(not hex_ or hex_ in FAMILY,'Unknown existing scheme color '+str(hex_))
   current=FAMILY[hex_] if hex_ else 'black'
   outcome='same_family' if current==observed else 'different_family'
   results.append({'ref':ref,'exact_word':word,'unicode_target':f'U+{ord(target):04X}','target_occurrence_in_word':occurrence,'source_offset_codepoints':i,'observed_printed_family':observed,'existing_display_family':current,'existing_display_color':hex_,'existing_rule':attr.get('data-rule'),'existing_class':attr.get('data-class'),'outcome':outcome,'visual_note':note,'reviewApproved':False})
  report={'page':PAGE,'original_scan_sha256':HASH,'status':'sample_comparison_only','samples':len(results),'summary':dict(Counter(x['outcome'] for x in results)),'observations':results,'original_palette_approved':False,'note':'A same-family result is not proof of Tajweed correctness; a difference does not imply a Tajweed error because the two printed schemes differ. Do not convert colors or rules automatically.'}
  Path(out).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
  print('Original scan mark comparison:',report['samples'],'observations;',report['summary'])
  for x in results:print(x['ref'],x['unicode_target'],x['observed_printed_family'],'vs',x['existing_display_family'],x['outcome'])

apk, source_dir, output = map(Path, sys.argv[1:])
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def require(ok, msg):
    if not ok: raise ValueError(msg)
def digest(b): return sha256(b).hexdigest()
def manifest(name, expected, edition):
    raw=(source_dir/name).read_bytes()
    require(digest(raw)==expected, name+' digest mismatch')
    data=json.loads(raw);require(data['edition']==edition,'Incorrect image edition')
    items=data['images'];require([m['page'] for m in items]==list(range(1,605)), 'Page order/count')
    return items
orig=manifest('images_manifest_tajweed.json','25cff417c96ec49fe16ae0eb3fa469c861834294acc9cab84750c0fae37c16cf','hafs-tajweed-z20240806xx')
interactive=manifest('images_manifest.json','6502f693bf9171b7dd5a0b35699eae8e9be40bd384d6cb2d43d571440235d638','hafs-qcf-v1-rendered-1')
independent=read(source_dir/'hafs.json');edition=read(source_dir/'hafs-quran-text.json');corpus=read(source_dir/'rules.json');scheme=read(source_dir/'dar-al-maarifa.json')
require(edition['riwayah']==corpus['riwayah']=='hafs-an-asim','Riwayah mismatch')
require(independent['provenance']['text']['sha256']==edition['source']['kfgqpc']['sha256']=='cdec7341b7c684e7b8dd469c4b68988914d2784e924c7e6cbb9cb4b57c24f013','Pinned text provenance mismatch')
require(independent['counting']['ayah_count']==6236,'Source ayah count')
refs=[f"{s['number']}:{a}" for s in independent['surahs'] for a in range(1,s['ayah_count']+1)]
require(len(refs)==6236 and len(set(refs))==6236 and len(independent['ayah_starts'])==6236,'Source IDs/count')
require(list(edition['ayahs'])==refs,'Edition order mismatch')
marks=defaultdict(list)
for word,type_ in independent.get('marks',[]):marks[word].append(type_)
rules={r['id']:r for r in corpus['rules']}
classes={c['id']:c['color'].lower() for c in scheme['classes']}
used=Counter(); colored=0
class AuditSpans(SafeSpans):
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        a=dict(attrs); rule=rules[a['data-rule']]; cls=a['data-class']
        require(rule['status']=='stable' and not rule.get('needsReview') and not(rule.get('disputed') and not rule['disputed'].get('resolved_by')),'Excluded rule rendered: '+rule['id'])
        require(cls in classes and a['style'].lower()=='color:'+classes[cls],'Scheme color mismatch')
        require('tajweed' in a['class'].split(),'Missing Tajweed class')
        used[cls]+=1
def jsdata(z,path,prefix):
    s=z.read(path).decode('utf-8').strip()
    require(s.startswith(prefix) and s.endswith(';'),'Malformed '+path)
    return json.loads(s[len(prefix):-1])
with ZipFile(apk) as z:
    pages=jsdata(z,'assets/interactive-data.js','window.MUSHAF_DATA=')
    large=jsdata(z,'assets/large-reader-data.js','window.MUSHAF_LARGE=')
    require(len(pages)==604 and list(large['verses'])==refs,'APK verse or page order mismatch')
    require(large['source']=='18efc6e299a54d3ac36ec293f09dab634b3a4719','APK rule revision mismatch')
    for rows,folder in [(orig,'pages'),(interactive,'interactive-pages')]:
        names={n for n in z.namelist() if re.fullmatch(f'assets/{folder}/[0-9]{{3}}[.]webp',n)}
        require(len(names)==604,'APK image count '+folder)
        for m in rows:
            name=f"assets/{folder}/{m['page']:03}.webp"
            require(digest(z.read(name))==m['sha256'],'Image digest mismatch: '+name)
    for i,p in enumerate(pages):
        require([f'{s}:{a}' for s,a,_ in p]==interactive[i]['ayahs'],'Page ayah mismatch '+str(i+1))
    require([f'{s}:{a}' for p in pages for s,a,_ in p]==refs,'APK geometry verse ordering')
    for i,key in enumerate(refs):
        start=independent['ayah_starts'][i]
        end=independent['ayah_starts'][i+1] if i+1<len(refs) else len(independent['words'])
        words=[]
        for pos in range(start,end):
            word=independent['words'][pos]
            for k in marks[pos]:
                mt=independent['mark_types'];m=mt[str(k)] if isinstance(mt,dict) else mt[k];word=m['sign']+' '+word if m['side']=='before' else word+m['sign']
            words.append(word)
        plain,html=large['verses'][key]
        require(plain==edition['ayahs'][key]==' '.join(words),'Text mismatch at '+key)
        parser=AuditSpans();parser.feed(html);parser.close()
        require(not parser.depth and ''.join(parser.plain).replace('\u200d','')==plain,'Rendered text mismatch at '+key)
        if 'class="tajweed' in html: colored+=1
    pilot=read(Path(__file__).with_name('original_geometry_pilot.json'))
    for p in pilot['pages']:
        m=orig[p['page']-1]
        require((p['width'],p['height'],p['sha256'])==(m['width'],m['height'],m['sha256']),'Pilot image metadata mismatch')
        require([f'{s}:{a}' for s,a,_ in p['verses']]==interactive[p['page']-1]['ayahs'],'Pilot verse order mismatch')
    # Run existing all-verse geometry center test with the APK asset extracted; no image publishing.
    target=Path('bechir-mushaf-android/app/src/main/assets/interactive-data.js')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(z.read('assets/interactive-data.js'))
# Creates local temporary comparison file only, NOT uploaded.
make(apk,output.parent/'private-local-review.html')
report={'result':'passed_technical_checks_only','apk_version':'1.3.0','ayah_text_roundtrips':len(refs),'original_image_hashes':len(orig),'interactive_image_hashes':len(interactive),'interactive_page_ayah_orders':len(pages),'ayahs_with_color_markup':colored,'rendered_scheme_spans_by_class':dict(used),'pilot_pages':len(pilot['pages']),'pilot_ayahs':sum(len(p['verses']) for p in pilot['pages']),'human_tajweed_review':'not completed','original_geometry':'draft only','original_palette_matching':'not approved','release':'not published'}
audit(apk,output.parent/'mark-comparison.json')
report['printed_mark_sample']=json.loads((output.parent/'mark-comparison.json').read_text(encoding='utf-8'))
report['fatiha_original_palette_pilot']=make_fatiha_preview(apk,output.parent/'fatiha-palette-preview.html')
output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2))
