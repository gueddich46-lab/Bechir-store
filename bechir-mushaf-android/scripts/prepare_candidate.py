#!/usr/bin/env python3
"""Offline candidate: verify original published scans and matching interactive edition."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import hashlib, json, zipfile, sys, time
from PIL import Image
from io import BytesIO

root=Path(__file__).resolve().parents[2]
assets=root/"bechir-mushaf-android/app/src/main/assets"
assets.mkdir(parents=True,exist_ok=True)
pin="efe98319069abf77199bfa2e55a7191f12615bea"
base=f"https://raw.githubusercontent.com/ahmedabdalharith/Quran-Mushaf-Data/{pin}/data/"
edition="hafs-qcf-v1-rendered-1"
def digest(b): return hashlib.sha256(b).hexdigest()
def require(ok, msg):
    if not ok: raise ValueError(msg)
def fetch(path, expected=None, size=None):
    for i in range(4):
        try:
            with urlopen(base+path,timeout=45) as r: b=r.read(20*1024*1024+1)
            require(len(b)<=20*1024*1024, path+" too large")
            require(expected is None or digest(b)==expected,path+" hash mismatch")
            require(size is None or len(b)==size,path+" size mismatch")
            return b
        except Exception:
            if i==3: raise
            time.sleep(i+1)
manifest=json.loads(fetch("manifest.json"))
require(manifest["edition"]==edition,"edition mismatch")
records={f["path"]:f for f in manifest["files"]}
def checked(path):
    f=records[path]
    return fetch(path,f["sha256"],f["bytes"])
images=json.loads(fetch("images_manifest.json","6502f693bf9171b7dd5a0b35699eae8e9be40bd384d6cb2d43d571440235d638"))["images"]
original=json.loads(fetch("images_manifest_tajweed.json","25cff417c96ec49fe16ae0eb3fa469c861834294acc9cab84750c0fae37c16cf"))["images"]
require([p["page"] for p in images]==list(range(1,605)),"interactive page count")
require([p["page"] for p in original]==list(range(1,605)),"original page count")
published=Path(sys.argv[1])
# Verify entire source APK before reading a single asset.
with published.open("rb") as f:
    require(hashlib.file_digest(f,"sha256").hexdigest()=="28284bcadd8ca8fd51d4e98e548c085cb4a20f00bf480e7198bd41667da033a6","official original APK changed")
for folder in ["pages","interactive-pages"]:
    (assets/folder).mkdir(exist_ok=True)
with zipfile.ZipFile(published) as apk:
    for p in original:
        n=p["page"]
        b=apk.read(f"assets/pages/{n:03}.webp")
        require(digest(b)==p["sha256"],f"original image {n} hash mismatch")
        (assets/"pages"/f"{n:03}.webp").write_bytes(b)
def page_data(p):
    n=p["page"]
    require(p["coordinate_system"]==edition and (p["width"],p["height"])==(900,1437),f"image edition {n}")
    require(p["image"]==f"images/hafs/{n:03}.webp",f"image path {n}")
    b=checked(p["image"])
    require(digest(b)==p["sha256"],f"image hash {n}")
    with Image.open(BytesIO(b)) as im:
        require(im.format=="WEBP" and im.size==(900,1437),f"image size {n}")
        im.verify()
    c=json.loads(checked(f"coordinates/ayah/{n:03}.json"))
    require(c["page"]==n and c["coordinate_system"]==edition and (c["reference_width"],c["reference_height"])==(900,1437),f"geometry edition {n}")
    require([a["ayah_id"] for a in c["ayahs"]]==p["ayahs"],f"verse identifiers {n}")
    result=[]
    for a in c["ayahs"]:
        s,v=a["surah"],a["ayah"]
        require(a["ayah_id"]==f"{s}:{v}" and a["page"]==n and a["coordinate_system"]==edition and (a["reference_width"],a["reference_height"])==(900,1437),f"verse geometry {n}")
        rects=[]
        for poly in a["polygons"]:
            require(len(poly)==4,f"non-rectangular polygon {n}")
            x1=min(x for x,y in poly); x2=max(x for x,y in poly)
            y1=min(y for x,y in poly); y2=max(y for x,y in poly)
            require(0<=x1<x2<=900 and 0<=y1<y2<=1437 and {tuple(pt) for pt in poly}=={(x1,y1),(x1,y2),(x2,y1),(x2,y2)},f"invalid rectangle {n}")
            rects.append([x1,y1,x2,y2])
        require(rects,f"missing geometry {n}")
        result.append([s,v,rects])
    (assets/"interactive-pages"/f"{n:03}.webp").write_bytes(b)
    return result
with ThreadPoolExecutor(max_workers=8) as pool:
    data=list(pool.map(page_data,images))
counts=[7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6]
expected=[(s,v) for s,count in enumerate(counts,1) for v in range(1,count+1)]
require([(s,v) for p in data for s,v,_ in p]==expected,"verses missing, duplicated or out of sequence")
(assets/"interactive-data.js").write_text("window.MUSHAF_DATA="+json.dumps(data,separators=(",",":"))+";",encoding="utf-8")
html=(root/"bechir-mushaf-android/scripts/interactive-reader.html").read_text(encoding="utf-8")
audio_js = r"""
<script>
(function(){
 const bridge=window.BechirAudio;
 if(!bridge)return;
 const original=window.ayahUrl;
 // The existing player calls ayahUrl when selecting each verse.
 window.ayahUrl=function(s,a){
   const name=String(s).padStart(3,'0')+String(a).padStart(3,'0')+'.mp3';
   return bridge.has(s,a)?'https://bechir-audio.local/'+name:original(s,a);
 };
 const btn=document.getElementById('download');
 if(!btn)return;
 btn.textContent='⬇ تنزيل صوت السورة';
 btn.onclick=function(){
  const s=Number(document.getElementById('surahAudio').value)||1;
  const count=AYAH_COUNTS[s-1];
  if(bridge.busy()){alert('يجري تنزيل سورة بالفعل، انتظر اكتمالها.');return}
  if(confirm('تنزيل تلاوة الحصري لسورة '+SURAHS[s-1]+' ('+count+' آية)؟\\nسيتم حفظ الصوت داخل التطبيق للاستماع دون إنترنت.')){
   btn.textContent='⏳ بدء التنزيل';
   bridge.downloadSurah(s,count);
  }
 };
 window.audioDownloadProgress=function(s,done,total,error){
  btn.textContent=error?'⚠ تعذر التنزيل':done===total?'✓ اكتمل صوت السورة':'⬇ تنزيل '+done+'/'+total;
  if(error)alert('تعذر التنزيل، يمكنك المحاولة مجددًا لاستكمال الملفات المحفوظة. '+error);
  else if(done===total)alert('اكتمل تنزيل سورة '+SURAHS[s-1]+'. يمكنك الآن الاستماع إليها دون إنترنت.');
 };
})();
</script>
"""

html=html.replace("</body>",audio_js+"</body>")
(assets/"index.html").write_text(html,encoding="utf-8")
print("Verified 604 original + 604 interactive pages, 6236 verse geometries and identities.")
