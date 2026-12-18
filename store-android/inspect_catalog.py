"""Inspect only the already approved download URLs; never infer package/version by label."""
import json, re, pathlib, subprocess, sys, tempfile, concurrent.futures, hashlib
base=pathlib.Path(__file__).resolve().parent / 'app' / 'src' / 'main'
apps=json.loads(re.search(r'const apps=(\[.*?\]);',(base/'assets/index.html').read_text(),re.S).group(1))
tools=pathlib.Path(sys.argv[1])
expected=json.loads((base.parents[3]/'catalog/catalog-v1.json').read_text())['metadata']
def run(args): return subprocess.run(args,capture_output=True,text=True,check=True,timeout=60,encoding='utf-8',errors='replace').stdout
def inspect(item):
 i,a=item; url=a.get('apk','')
 if not url or not re.match(r'^https://(github\.com/gueddich46-lab/|gueddich46-lab\.github\.io/Bechir-store/|raw\.githubusercontent\.com/gueddich46-lab/)',url): return i,None
 try:
  with tempfile.TemporaryDirectory() as d:
   f=pathlib.Path(d)/'app.apk'
   run(['curl','--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https','--connect-timeout','8','--max-time','40','--max-filesize','250000000','--output',str(f),url])
   pinned=expected.get(str(i),{}).get('sha256')
   if i==15:
    assert pinned=='40f8824708421be8a8a80666704b9330fe0711275b5b876322eca8a631a32a23', 'Approved LIVE hash changed'
   if pinned:
    assert re.fullmatch(r'[a-f0-9]{64}',pinned) and hashlib.sha256(f.read_bytes()).hexdigest()==pinned, 'APK differs from the verified catalog digest'
   badging=run([str(tools/'aapt'),'dump','badging',str(f)])
   line=next(x for x in badging.splitlines() if x.startswith('package:'))
   values=dict(re.findall(r"(\w+)='([^']*)'",line))
   name=values['name']; code=int(values['versionCode'])
   if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+',name): raise ValueError('invalid package ID')
   sigs=run([str(tools/'apksigner'),'verify','--print-certs',str(f)])
   certs=sorted(set(re.findall(r'^Signer #\d+ certificate SHA-256 digest:\s*([a-fA-F0-9]{64})\s*$',sigs,re.M)))
   if not certs: raise ValueError('no verified signer')
   print(f'{i}: {a["name"]} verified {name} {code}',flush=True)
   record={'package':name,'code':code,'label':values.get('versionName',''),'signers':[x.lower() for x in certs]}
   if pinned: record['sha256']=pinned
   return i,record
 except Exception as e:
  print(f'{i}: {a["name"]} unavailable ({type(e).__name__})',flush=True)
  return i,None
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 results=dict(pool.map(inspect,enumerate(apps)))
meta={str(k):v for k,v in results.items() if v}
assert meta.get('15',{}).get('package')=='com.bechir.live.iconpreview' and meta['15']['code']==19,'Approved LIVE preview could not be verified from download link'
(base/'assets/catalog-meta.json').write_text(json.dumps(meta,ensure_ascii=False))
packages=sorted(set(m['package'] for m in meta.values()))
manifest=base/'AndroidManifest.xml'
xml=manifest.read_text()
marker='<!-- VERIFIED_CATALOG_QUERIES -->'
assert marker in xml
xml=xml.replace(marker,'<queries><intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent>'+''.join('<package android:name="'+p+'"/>' for p in packages)+'</queries>' if packages else '')
manifest.write_text(xml)
print('Verified:',len(meta),'of',sum(bool(a.get('apk')) for a in apps),flush=True)


