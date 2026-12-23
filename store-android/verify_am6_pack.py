"""Validate pack provenance, bounded local audio, and all earlier APK assets."""
import hashlib,json,re,sys,unicodedata,zipfile
from pathlib import Path
root=Path('store-android');assets=root/'app/src/main/assets';pack=assets/'am6'
source=json.loads((root/'scripts/am6_phrases.json').read_text(encoding='utf-8'))
manifest=json.loads((pack/'manifest.json').read_text(encoding='utf-8'))
def key(text):
    normalized=re.sub(r'[\u064b-\u065f\u0670]','',unicodedata.normalize('NFC',text)).strip()
    return hashlib.sha256(normalized.encode('utf-8')).hexdigest()+'.ogg'
def sha(data):return hashlib.sha256(data).hexdigest()
expected={key(p['text']) for p in source['phrases']}|{'fallback.ogg'}
assert len(expected)==44 and expected==set(manifest['clips'])
assert (manifest['voice'],manifest['voice_index'],manifest['model_revision'],manifest['frontend_revision'])==('am6',1,'8562a4e','e342d3b')
assert (manifest['sample_rate'],manifest['speed'],manifest['pitch_shift'],manifest['pitch_range'])==(24000,1,0,1)
assert all(re.fullmatch('[0-9a-f]{64}',manifest[k]) for k in ('model_sha256','catt_encoder_sha256','catt_decoder_sha256'))
html=(assets/'index.html').read_text(encoding='utf-8')
for p in source['phrases']:assert p['text'] in html,p['text']
short=re.search(r'const shortDescriptions=\{(.*?)\n \};',html,re.S)[1];tour=re.search(r'const tour=\[(.*?)\n \];',html,re.S)[1]
assert {key(p) for p in re.findall(r":\s*'([^']+)'",short)}<=expected
assert {key(p) for p in re.findall(r"\[\s*'[^']+'\s*,\s*'([^']+)'",tour)}<=expected
extra={'manifest.json','UPSTREAM-LICENSE.txt','CATT-LICENSE.txt','FRONTEND-LICENSE.txt'}
assert {p.name for p in pack.iterdir()}==expected|extra
for clip in expected:
    data=(pack/clip).read_bytes()
    assert data.startswith(b'OggS') and sha(data)==manifest['clips'][clip]['sha256']
    assert len(data)==manifest['clips'][clip]['bytes'] and 0<manifest['clips'][clip]['seconds']<=30
assert sum((pack/p).stat().st_size for p in expected)<1000000
for notice in extra-{'manifest.json'}:assert 'Apache' in (pack/notice).read_text(encoding='utf-8')
main=(root/'app/src/main/java/com/bechir/store/MainActivity.java').read_text()
assert 'TextToSpeech' not in main
for marker in ('getAssets().openFd(BoboAm6Key.forText(text))','getAssets().openFd("am6/fallback.ogg")','player.start()',
    'boboVoiceSequence.incrementAndGet();stopBoboVoice();if(web!=null)web.evaluateJavascript("if(window.boboNativeVisibility)window.boboNativeVisibility(false)"',
    'startupHandler.removeCallbacks(startupFailsafe);boboVoiceSequence.incrementAndGet();stopBoboVoice();','requestAudioFocus(focus)','abandonAudioFocusRequest(focus)','change<0)stopBoboVoice()'):
    assert marker in main,marker
if len(sys.argv)>1:
    prior=Path(sys.argv[1]);new=Path(sys.argv[2])
    assert sha(prior.read_bytes())=='d1b0c6060ae46544c170dddd1b5d09652784c728dcfcadbe48ea5480fc4385cf'
    with zipfile.ZipFile(prior) as a,zipfile.ZipFile(new) as b:
        inherited={p for p in a.namelist() if p.startswith('assets/') and not p.endswith('/')}
        new_assets={p for p in b.namelist() if p.startswith('assets/') and not p.endswith('/')}
        assert new_assets==inherited|{'assets/am6/'+p for p in expected|extra}
        for p in inherited-{'assets/index.html'}:assert a.read(p)==b.read(p),p
        assert b.read('assets/index.html')==(assets/'index.html').read_bytes()
        for p in expected|extra:assert b.read('assets/am6/'+p)==(pack/p).read_bytes(),p
        for p in expected:assert b.getinfo('assets/am6/'+p).compress_type==zipfile.ZIP_STORED,p
        assert not any(p.endswith('.onnx') or 'onnxruntime' in p.lower() or 'chaquopy' in p.lower() for p in b.namelist())
        assert new.stat().st_size-prior.stat().st_size<1200000
        print('PASS prior catalog/robot assets preserved; current tested HTML and exact AM6 pack bundled, no heavy runtime')
print('PASS AM6 44 hashed clips, all descriptions/tour/event utterances, size and licenses, local-only native bridge')
