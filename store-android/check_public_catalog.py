"""CI checks the actual published catalog link against bundled catalog and verified packages."""
import pathlib,json,re,sys,hashlib
root=pathlib.Path(__file__).resolve().parent
public=pathlib.Path(sys.argv[1]).read_bytes()
local=(root.parent/'catalog/catalog-v1.json').read_bytes()
assert public==local,'Public catalog bytes differ'
catalog=json.loads(local)
apps=json.loads(re.search(r'const apps=(\[.*?\]);',(root/'app/src/main/assets/index.html').read_text(),re.S).group(1))
assert catalog['schema']==1 and catalog['revision']>=1 and catalog['apps']==apps
actual=json.loads((root/'app/src/main/assets/catalog-meta.json').read_text())
for i,m in catalog['metadata'].items():
 for key in ('package','code','label','signers'):assert actual[i][key]==m[key],(i,key)
 if 'sha256' in m:assert actual[i]['sha256']==m['sha256'],(i,'sha256')
assert len(set(a['key'] for a in apps))==len(apps)
print('Public catalog, bundled fallback, and verified APK identity data match.')
