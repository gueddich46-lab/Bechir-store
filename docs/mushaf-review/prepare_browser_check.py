#!/usr/bin/env python3
"""Exercise the candidate color toggle in Chrome using the real previously bundled Quran assets."""
from pathlib import Path
from zipfile import ZipFile
import sys, re

apk, dest = map(Path,sys.argv[1:])
dest.mkdir(parents=True,exist_ok=True)
with ZipFile(apk) as z:
    for name in ['large-reader-data.js','interactive-data.js','quran-reading.ttf']:
        (dest/name).write_bytes(z.read('assets/'+name))
    for folder,numbers in [('pages',[3,4]),('interactive-pages',[3])]:
        (dest/folder).mkdir(exist_ok=True)
        for n in numbers:
            file=f'{folder}/{n:03}.webp'
            (dest/file).write_bytes(z.read('assets/'+file))
html=Path('bechir-mushaf-android/scripts/interactive-reader.html').read_text(encoding='utf-8')
init="""<script>localStorage.setItem('bechirMushafReaderMode','large');localStorage.setItem('bechirMushafPage','3');localStorage.removeItem('bechirMushafTajweedVisible');localStorage.removeItem('bechirMushafOriginalZoom');sessionStorage.setItem('bechirMushafIntroSeen','1');</script>"""
html=html.replace('<script src="interactive-data.js">',init+'<script src="interactive-data.js">',1)
# Do not contact external QR/audio hosts in this UI check.
html=re.sub(r'src="https://api[.]qrserver[.]com/[^"]+"','src=""',html)
test="""<script>
(async()=>{
 const check=(b,m)=>{if(!b)throw Error(m)};
 try{
  await document.fonts.ready;
  const mark=document.querySelector('.bigVerse .tajweed');
  check(mark,'Real verse must have existing color markup on page 3');
  const verse=mark.closest('.bigVerse'), prev=verse.innerHTML, num=verse.querySelector('.verseNumber'), numColor=getComputedStyle(num).color;
  const orig=getComputedStyle(mark).color;
  check(orig!==getComputedStyle(verse).color,'Initial color should differ');
  document.getElementById('legendBtn').click();
  document.getElementById('tajweedToggle').click();
  check(getComputedStyle(mark).color===getComputedStyle(verse).color,'Plain mode color');
  check(prev===verse.innerHTML&&verse.isConnected,'Verse markup and DOM node preserved');
  check(getComputedStyle(num).color===numColor,'Verse number unaffected');
  check(localStorage.getItem('bechirMushafTajweedVisible')==='0','Preference off stored');
  check(document.getElementById('tajweedToggle').getAttribute('aria-pressed')==='false','Accessible state off');
  document.getElementById('legendClose').click();
  document.getElementById('next').click();
  check(document.getElementById('bigReader').classList.contains('tajweed-off'),'Page change retains plain mode');
  document.getElementById('prev').click();
  const again=document.querySelector('.bigVerse .tajweed');
  check(again&&getComputedStyle(again).color===getComputedStyle(again.closest('.bigVerse')).color,'Previous page remains plain');
  document.getElementById('legendBtn').click();
  document.getElementById('tajweedToggle').click();
  check(getComputedStyle(again).color===orig,'Switch restores original color');
  check(localStorage.getItem('bechirMushafTajweedVisible')==='1','Preference on stored');
  document.getElementById('legendClose').click();
  const modes=document.getElementById('mode'),img=document.getElementById('pageImage'),view=document.getElementById('viewer');
  const choose=m=>{modes.value=m;modes.dispatchEvent(new Event('change'))};
  const settle=async()=>{await img.decode();await new Promise(r=>setTimeout(r,50));};
  document.body.dataset.reviewStage='load-original-page';choose('originalLarge');await settle();
  check(img.getAttribute('src')==='pages/003.webp'&&img.dataset.ready==='1','Original scan source, not substitute');
  check(view.classList.contains('originalMagnified')&&getComputedStyle(view).direction==='rtl','Dedicated RTL original mode');
  check(img.naturalWidth===600&&img.naturalHeight===933,'Original dimensions');
  const r=img.getBoundingClientRect(),v=view.getBoundingClientRect();
  check(r.width>view.clientWidth*1.4,'Original magnification default 150 percent');
  check(Math.abs(r.height/r.width-933/600)<0.01,'No cropping or distortion');
  check(getComputedStyle(img).filter==='none','No recoloring filter');
  check(view.scrollWidth>view.clientWidth&&view.scrollHeight>view.clientHeight,'Both directions accessible');
  check(Math.abs(r.right-v.right)<4,'Start at right edge');
  view.scrollLeft=-100000;view.scrollTop=100000;
  check(view.scrollLeft<0&&view.scrollTop>0,'Can reach other side and lower part');
  document.body.dataset.reviewStage='scroll-and-zoom';document.getElementById('zoomIn').click();
  check(localStorage.getItem('bechirMushafOriginalZoom')==='1.75','Dedicated zoom stored');
  document.body.dataset.reviewStage='original-page-navigation';document.getElementById('next').click();await settle();
  check(img.getAttribute('src')==='pages/004.webp'&&Math.abs(view.scrollLeft)<1&&view.scrollTop===0,'Next page retains zoom, starts at top right');
  check(document.getElementById('zoomLabel').textContent==='175%','Next page retains magnification');
  document.getElementById('prev').click();await settle();
  img.click();
  check(document.getElementById('ayahPanel').style.display==='block','Original image still opens verse selection');
  check(!document.getElementById('audio').getAttribute('src'),'No guessed automatic verse playback');
  document.getElementById('closeAyah').click();
  document.body.dataset.reviewStage='switch-reading-modes';choose('large');
  check(!view.classList.contains('originalMagnified')&&document.querySelector('.bigVerse .tajweed'),'Existing large text mode remains available');
  choose('interactive');await settle();
  check(img.getAttribute('src')==='interactive-pages/003.webp','Existing interactive mode unchanged');
  choose('originalLarge');await settle();
  check(document.getElementById('zoomLabel').textContent==='175%','Magnification preference restored');
  document.body.dataset.reviewTest='PASS';
 }catch(e){document.body.dataset.reviewTest='FAIL';document.body.dataset.reviewError=e.message;}
})();
</script>"""
assert '</body>' in html
(dest/'index.html').write_text(html.replace('</body>',test+'</body>'),encoding='utf-8')
