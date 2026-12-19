import json,re,sys,zipfile,subprocess,hashlib
from pathlib import Path
ROOT=Path("store-android/app/src/main")
ASSETS=ROOT/"assets"
MANIFEST=ROOT/"AndroidManifest.xml"
BASE="39910c496f55b99f5027a3ad7c67ba5a9736d8ac"
HASH="28284bcadd8ca8fd51d4e98e548c085cb4a20f00bf480e7198bd41667da033a6"
def checked_digest(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def restore(old,mushaf,bt):
    assert checked_digest(mushaf)==HASH
    badging=subprocess.check_output([bt+"/aapt","dump","badging",mushaf],text=True)
    match=re.search(r"^package: name='([^']+)' versionCode='([0-9]+)' versionName='([^']*)'",badging,re.M)
    assert match
    pkg,code,label=match.groups()
    assert re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+",pkg)
    cert=subprocess.check_output([bt+"/apksigner","verify","--print-certs",mushaf],text=True)
    signers=sorted(set(re.findall(r"certificate SHA-256 digest: ([a-f0-9]{64})",cert)))
    assert len(signers)==1
    record={"package":pkg,"code":int(code),"label":label,"signers":signers,"sha256":HASH}
    with zipfile.ZipFile(old) as z:
        assert z.read("assets/index.html")==subprocess.check_output(["git","show",BASE+":store-android/app/src/main/assets/index.html"])
        meta=json.loads(z.read("assets/catalog-meta.json"))
    assert "9" not in meta
    assert pkg not in {v["package"] for v in meta.values()}
    meta["9"]=record
    (ASSETS/"catalog-meta.json").write_text(json.dumps(meta,separators=(",",":")),encoding="utf-8")
    packages=sorted({m["package"] for m in meta.values()})
    xml=MANIFEST.read_text(encoding="utf-8")
    marker="<!-- VERIFIED_CATALOG_QUERIES -->"
    assert xml.count(marker)==1
    xml=xml.replace(marker,'<queries><intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent>'+''.join('<package android:name="'+p+'"/>' for p in packages)+'</queries>')
    MANIFEST.write_text(xml,encoding="utf-8")
    Path("mushaf-metadata.json").write_text(json.dumps(record,separators=(",",":")),encoding="utf-8")
    print("MUSHAF_METADATA="+json.dumps(record,separators=(",",":")))
def verify(old,new):
    with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b:
        old_assets={p for p in a.namelist() if p.startswith("assets/")}
        new_assets={p for p in b.namelist() if p.startswith("assets/")}
        assert old_assets==new_assets
        for p in old_assets-{"assets/index.html","assets/catalog-meta.json"}:assert a.read(p)==b.read(p),p
        before=json.loads(a.read("assets/catalog-meta.json"));after=json.loads(b.read("assets/catalog-meta.json"))
        rec=after.pop("9")
        assert before==after and rec==json.loads(Path("mushaf-metadata.json").read_text())
        def apps(h):return re.search(r"const apps=(\[.*?\]);",h.decode(),re.S).group(1)
        assert apps(a.read("assets/index.html"))==apps(b.read("assets/index.html"))
        assert b.read("assets/index.html")== (ASSETS/"index.html").read_bytes()
    print("PASS: catalog entries and other metadata unchanged; only verified Mushaf identity added.")
if sys.argv[1]=="restore":restore(*sys.argv[2:])
else:verify(*sys.argv[2:])
