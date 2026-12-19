#!/usr/bin/env python3
"""Prepare 1.4.0 using byte-identical assets from previously verified signed 1.3.0.
The workflow verifies the base APK SHA256, permanent signer and package first.
No Quran source text, images, annotations, geometry, font, or audio bridge regeneration.
"""
import ast, base64, hashlib, json, sys
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
from PIL import Image

root=Path(__file__).resolve().parents[2]
assets=root/'bechir-mushaf-android/app/src/main/assets'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def listing(z):
    names=[n for n in z.namelist() if n.startswith('assets/') and not n.endswith('/')]
    require(len(names)==len(set(names)),'Duplicate APK assets')
    for n in names:
        p=PurePosixPath(n)
        require(not p.is_absolute() and '..' not in p.parts and '\\' not in n,'Unsafe APK asset path')
    return set(names)
def verify(base,new):
    with ZipFile(base) as old, ZipFile(new) as candidate:
        names=listing(old)
        require(names==listing(candidate),'APK asset inventory changed')
        for n in sorted(names):
            if n=='assets/index.html':
                require(candidate.read(n)==(assets/'index.html').read_bytes(),'Candidate HTML mismatch')
            else:
                require(digest(old.read(n))==digest(candidate.read(n)),'Unexpected asset change '+n)
        print('All',len(names)-1,'non-HTML APK assets byte-identical; new HTML exactly matches prepared source.')
def prepare(base, old_template):
    script=root/'bechir-mushaf-android/scripts/prepare_candidate.py'
    tree=ast.parse(script.read_text(encoding='utf-8'))
    matches=[n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='audio_js' for t in n.targets)]
    require(len(matches)==1,'Audio bridge declaration not unique')
    bridge=ast.literal_eval(matches[0])
    old=Path(old_template).read_text(encoding='utf-8')
    latest=(root/'bechir-mushaf-android/scripts/interactive-reader.html').read_text(encoding='utf-8')
    require(old.count('</body>')==latest.count('</body>')==1,'HTML insertion anchor not unique')
    with ZipFile(base) as z:
        names=listing(z)
        require(z.read('assets/index.html')==old.replace('</body>',bridge+'</body>').encode('utf-8'),'Base HTML does not match pinned source plus audio bridge')
        require({f'assets/{folder}/{n:03}.webp' for folder in ['pages','interactive-pages'] for n in range(1,605)}<=names,'Missing original/interative pages')
        require({'assets/large-reader-data.js','assets/interactive-data.js','assets/quran-reading.ttf'}<=names,'Missing text, geometry or font')
        for f in assets.rglob('*'):
            if f.is_file():
                n='assets/'+f.relative_to(assets).as_posix()
                require(n in names and f.read_bytes()==z.read(n),'Unexpected tracked asset differs '+n)
        for n in sorted(names):
            dest=assets/PurePosixPath(n).relative_to('assets')
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(n))
        print('Preserved',len(names),'existing APK assets before updating HTML.')
    (assets/'index.html').write_text(latest.replace('</body>',bridge+'</body>'),encoding='utf-8')
    catalog=json.loads((root/'catalog/catalog-v1.json').read_text(encoding='utf-8'))
    icon=next(a['icon'] for a in catalog['apps'] if a['key']=='mushaf')
    require(icon.startswith('data:image/webp;base64,'),'Original catalog icon type')
    raw=base64.b64decode(icon.split(',',1)[1],validate=True)
    require(digest(raw)=='00f3cee51b01261514f842b9d05cf49fb7dca11833b86d63bff05031abd33741','Approved catalog icon changed')
    im=Image.open(BytesIO(raw)).convert('RGBA')
    require(im.size==(512,512),'Unexpected icon dimensions')
    dest=root/'bechir-mushaf-android/app/src/main/res/drawable-nodpi/app_icon.png'
    dest.parent.mkdir(parents=True,exist_ok=True)
    im.save(dest)
    require(Image.open(dest).tobytes()==im.tobytes(),'Icon pixel mismatch')
    print('Approved icon reproduced pixel-identically; existing audio bridge preserved.')
if __name__=='__main__':
    require(len(sys.argv)==4,'Usage: prepare_14_candidate.py prepare BASE OLD_TEMPLATE or verify BASE NEW')
    cmd,base,arg=sys.argv[1:]
    if cmd=='prepare':prepare(base,arg)
    elif cmd=='verify':verify(base,arg)
    else:raise ValueError('Unknown command')
