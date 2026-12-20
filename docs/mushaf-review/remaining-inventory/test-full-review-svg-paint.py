import sys, collections,json,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
file=Path(sys.argv[1]);screenshot=Path(sys.argv[2])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),args=['--no-sandbox'])
 page=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 page.goto(file.as_uri());page.wait_for_function("document.body.dataset.reviewTest==='rendered'")
 total=0
 for w,h in [(320,568),(390,844),(768,1024),(1024,768),(1280,800)]:
  page.set_viewport_size({'width':w,'height':h})
  for n in [1,2,37,305,483,552,604]:
   result=page.evaluate("""n=>{show(n);const ps=[...reader.querySelectorAll('path[data-ink]')],rows=d.pages[n-1].flatMap(r=>r[2].flatMap(w=>w[2]));const geom=()=>ps.map(p=>[p.dataset.glyph,p.getAttribute('d'),p.getAttribute('transform')]);const initial=JSON.stringify(geom());const match=ps.length===rows.length&&ps.every((p,i)=>p.getAttribute('d')===outlines.get('g'+rows[i][0])&&p.dataset.ink===String(rows[i][3])&&p.getAttribute('transform')==='translate('+rows[i][1]+' '+(-rows[i][2])+') scale(1 -1)');const check=(palette,mono)=>ps.every((p,i)=>p.getAttribute('fill')===palette[mono?0:rows[i][3]]&&getComputedStyle(p).fill===('rgb('+palette[mono?0:rows[i][3]].slice(1).match(/../g).map(x=>parseInt(x,16)).join(', ')+')')&&((getComputedStyle(p).display==='none')===Boolean(mono&&rows[i][4])));const light=check(d.palette,false);document.getElementById('toggle').click();const plain=check(d.palette,true);document.getElementById('toggle').click();const restored=check(d.palette,false);document.getElementById('night').click();const dark=check(nightPalette,false);document.getElementById('toggle').click();const darkPlain=check(nightPalette,true);document.getElementById('night').click();document.getElementById('toggle').click();const zoom=document.getElementById('size');zoom.value='52';zoom.dispatchEvent(new Event('input'));const fits=document.documentElement.scrollWidth<=innerWidth+1;zoom.value='34';zoom.dispatchEvent(new Event('input'));return {ok:match&&light&&plain&&restored&&dark&&darkPlain&&initial===JSON.stringify(geom())&&fits,colors:[...new Set(rows.map(x=>x[3]))],paths:ps.length}}""",n)
   assert result['ok'],(w,h,n,result)
   total+=1
 page.set_viewport_size({'width':768,'height':1024})
 page.evaluate('show(2)')
 page.locator('#reader').screenshot(path=str(screenshot),animations='disabled')
 # Verify actual rendered screenshot has pixels from every palette color on page 2.
 im=Image.open(screenshot).convert('RGB');hist=collections.Counter(im.getdata())
 palette=page.evaluate('d.palette');pixels={c:hist[tuple(bytes.fromhex(c[1:]))] for c in palette}
 assert all(v>0 for v in pixels.values()),pixels
 print(json.dumps({'viewportPageChecks':total,'renderedPalettePixelCountsPage2':pixels,'originalGeometryPreserved':True,'physicalAndroidTest':False}))
 b.close()
