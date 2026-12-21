import base64,json,re,sys,zipfile
from pathlib import Path
root=Path('store-android/app/src/main')
with zipfile.ZipFile(sys.argv[1]) as apk:
    assets=json.loads(re.search(r'const ASSETS=(\{.*?\});',apk.read('assets/index.html').decode()).group(1))
    for key,name in [('b','store_brand_b.webp'),('robot','store_intro_robot.webp')]:
        src=(root/'res/drawable-nodpi'/name).read_bytes()
        assert src==base64.b64decode(assets[key].split(',')[1]),key
        # AAPT can shorten resource paths; match the exact bytes wherever packaged.
        assert any(apk.read(p)==src for p in apk.namelist() if p.startswith('res/') and p.endswith('.webp')),name
    badging=Path(sys.argv[2]).read_text()
    icons=re.findall(r"^application-icon-\d+:'([^']+)'",badging,re.M)
    if not icons:
        icons=re.findall(r"^application:.*? icon='([^']+)'",badging,re.M)
    assert icons, 'No launcher icon reported by AAPT'
    expected=base64.b64decode(assets['b'].split(',')[1])
    for icon in set(icons):
        assert apk.read(icon)==expected, ('Incorrect launcher icon',icon)
    print('PASS packaged launcher B and native robot artwork are exactly the approved dock assets.')
