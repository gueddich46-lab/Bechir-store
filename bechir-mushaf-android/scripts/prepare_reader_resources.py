#!/usr/bin/env python3
import base64, hashlib, json, pathlib, sys, zipfile
from PIL import Image
from fontTools.ttLib import TTFont
from io import BytesIO
root=pathlib.Path(__file__).resolve().parents[2]
assets=root/"bechir-mushaf-android/app/src/main/assets"
assets.mkdir(parents=True,exist_ok=True)
catalog=json.loads((root/"catalog/catalog-v1.json").read_text(encoding="utf-8"))
icon=next(a["icon"] for a in catalog["apps"] if a["key"]=="mushaf")
assert icon.startswith("data:image/webp;base64,")
raw=base64.b64decode(icon.split(",",1)[1],validate=True)
assert hashlib.sha256(raw).hexdigest()=="00f3cee51b01261514f842b9d05cf49fb7dca11833b86d63bff05031abd33741"
im=Image.open(BytesIO(raw)).convert("RGBA")
assert im.size==(512,512)
dest=root/"bechir-mushaf-android/app/src/main/res/drawable-nodpi/app_icon.png"
dest.parent.mkdir(parents=True,exist_ok=True)
im.save(dest)
assert Image.open(dest).tobytes()==im.tobytes()
print("Exact approved store icon: pixel-identical")
fontzip=pathlib.Path(sys.argv[1])
assert hashlib.file_digest(fontzip.open("rb"),"sha256").hexdigest()=="49c789c21305bed13d90d7500877b50d62db1e8e4d6f7715178e556319ddbda9"
with zipfile.ZipFile(fontzip) as z:
    fonts=[n for n in z.namelist() if n.endswith("/ScheherazadeNew-Regular.ttf")]
    assert len(fonts)==1, fonts
    (assets/"quran-reading.ttf").write_bytes(z.read(fonts[0]))
    lic=[n for n in z.namelist() if n.endswith("/OFL.txt")]
    assert len(lic)==1, lic
    (assets/"FONT-OFL.txt").write_bytes(z.read(lic[0]))
s=(assets/"large-reader-data.js").read_text(encoding="utf-8")
j=json.loads(s.removeprefix("window.MUSHAF_LARGE=").removesuffix(";"))
chars={ord(c) for v in j["verses"].values() for c in v[0] if not c.isspace()}
cmap=TTFont(assets/"quran-reading.ttf").getBestCmap()
missing=sorted(chars-set(cmap))
assert not missing, "Font missing source glyphs: "+str([hex(c) for c in missing])
print("Font coverage checked for all source Quran characters:", len(chars))
upstream=pathlib.Path(sys.argv[2])
for source,destname in [("LICENSE","QURAN-TEXT-AND-TAJWEED-LICENSE.txt"),("LICENSES/CC-BY-4.0.txt","TAJWEED-CC-BY-4.0.txt"),("packages/rules/LICENSE","TAJWEED-CORPUS-LICENSE.txt"),("packages/schemes/LICENSE","TAJWEED-SCHEME-LICENSE.txt")]:
    (assets/destname).write_bytes((upstream/source).read_bytes())
(assets/"SOURCES.txt").write_text("Hafs Quran text: King Fahd Glorious Quran Printing Complex via Quran.ws. https://github.com/quran-ws/quran-text\nTajweed rules and color scheme: Quran.ws / Quranpedia, CC BY 4.0. https://github.com/quran-ws/quran-tajweed\nPinned rule source: 18efc6e299a54d3ac36ec293f09dab634b3a4719\nScheme: dar-al-maarifa; uncertain/disputed/non-stable rules omitted. Generated colors are not independently proofread for publication.\nFont: Scheherazade New version 4.500, SIL OFL. https://github.com/silnrsi/font-scheherazade\nOriginal and interactive page images: see MUSHAF-CANDIDATE.md; original scan rights still require confirmation before public release.\n",encoding="utf-8")
