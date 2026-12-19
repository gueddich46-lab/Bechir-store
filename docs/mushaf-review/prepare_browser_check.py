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
html=Path('bechir-mushaf-android/scripts/interactive-reader.html').read_text(encoding='utf-8')
init="""<script>localStorage.setItem('bechirMushafReaderMode','large');localStorage.setItem('bechirMushafPage','3');localStorage.removeItem('bechirMushafTajweedVisible');sessionStorage.setItem('bechirMushafIntroSeen','1');</script>"""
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
  document.body.dataset.reviewTest='PASS';
 }catch(e){document.body.dataset.reviewTest='FAIL';document.body.dataset.reviewError=e.message;}
})();
</script>"""
assert '</body>' in html
(dest/'index.html').write_text(html.replace('</body>',test+'</body>'),encoding='utf-8')
