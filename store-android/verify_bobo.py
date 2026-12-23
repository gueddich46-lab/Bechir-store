import sys,re,zipfile,hashlib,json,base64
from pathlib import Path
root=Path('store-android/app/src/main')
old=Path(sys.argv[1]);assert hashlib.sha256(old.read_bytes()).hexdigest()=='3f8c423c1dc8e88100384a363b1606f148ff7c503530daf60ee61a6d0f647e2a'
new=(root/'assets/index.html').read_bytes()
with zipfile.ZipFile(old) as a:
 before=a.read('assets/index.html');assert hashlib.sha256(before).hexdigest()=='f3463580f4523106d86c131a19a861824e072644aa8874b48a3bb19ded5ba727'
 assert re.search(rb'const apps=(\[.*?\]);',before,re.S)[1]==re.search(rb'const apps=(\[.*?\]);',new,re.S)[1]
 assert a.read('assets/catalog-meta.json')==(root/'assets/catalog-meta.json').read_bytes()
 def assets(b):return json.loads(re.search(rb'const ASSETS=(\{.*?\});',b)[1])
 assert assets(before)['b']==assets(new)['b']
 assert base64.b64decode(assets(new)['robot'].split(',')[1])==(root/'res/drawable-nodpi/store_intro_robot.webp').read_bytes()
 if len(sys.argv)>2:
  with zipfile.ZipFile(sys.argv[2]) as b:
   assert set(p for p in a.namelist() if p.startswith('assets/'))==set(p for p in b.namelist() if p.startswith('assets/') and not p.startswith('assets/am6/'))
   assert b.read('assets/index.html')==new
   assert b.read('assets/catalog-meta.json')==a.read('assets/catalog-meta.json')
print('PASS exact published baseline, fallback catalog, package metadata and B artwork')
