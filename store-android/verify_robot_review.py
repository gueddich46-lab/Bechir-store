import json,sys,zipfile,subprocess,hashlib,re
from pathlib import Path
root=Path('store-android/app/src/main')
mode,old,*args=sys.argv[1:]
expected='65a365cf0511ab713a6fa0e8916842a60994e0da9ae9daed68913080badec39c'
with open(old,'rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()==expected, 'previous official artifact mismatch'
with zipfile.ZipFile(old) as a:
    if mode=='restore':
        original=subprocess.check_output(['git','show','39f3c8a9ea3cc13debf3a629762e30615ec538af:store-android/app/src/main/assets/index.html'])
        assert original==a.read('assets/index.html'),'source does not match installed official version'
        meta=a.read('assets/catalog-meta.json')
        (root/'assets/catalog-meta.json').write_bytes(meta)
        packages=sorted({m['package'] for m in json.loads(meta).values()})
        assert all(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+',p) for p in packages)
        manifest=root/'AndroidManifest.xml'
        xml=manifest.read_text()
        marker='<!-- VERIFIED_CATALOG_QUERIES -->'
        assert xml.count(marker)==1
        manifest.write_text(xml.replace(marker,'<queries><intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent>'+''.join('<package android:name="'+p+'"/>' for p in packages)+'</queries>'))
    elif mode=='verify':
        with zipfile.ZipFile(args[0]) as b:
            oldset={p for p in a.namelist() if p.startswith('assets/')}
            newset={p for p in b.namelist() if p.startswith('assets/')}
            assert oldset==newset
            for p in oldset-{'assets/index.html'}:assert a.read(p)==b.read(p),p
            before=a.read('assets/index.html');after=b.read('assets/index.html')
            assert after==(root/'assets/index.html').read_bytes()
            assert re.search(rb'const apps=(\[.*?\]);',before,re.S).group(1)==re.search(rb'const apps=(\[.*?\]);',after,re.S).group(1)
        print('Verified exact previous assets and catalog; only approved Robot interface changes.')
