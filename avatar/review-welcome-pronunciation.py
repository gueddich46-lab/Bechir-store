"""Generate one fixed welcome phrase using the exact pinned AM6 voice used by Abqari."""
from pathlib import Path
import json, sys, shutil, wave
import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download, hf_hub_download
out=Path('review-voice');out.mkdir(exist_ok=True)
model_repo='oddadmix/tiny-voca-arabic-v2.1';model_rev='8562a4e'
demo=snapshot_download('oddadmix/tiny-voca-arabic-v2',repo_type='space',revision='e342d3b',allow_patterns=['tiny_voca_ar/*','catt_tashkeel/*','LICENSE'])
sys.path.insert(0,demo)
from tiny_voca_ar.text import phonemize
from tiny_voca_ar.numbers import expand_numbers
model=hf_hub_download(model_repo,'onnx/model.onnx',revision=model_rev)
meta=json.loads(Path(hf_hub_download(model_repo,'onnx/model.json',revision=model_rev)).read_text())
assert meta['voices'][1]=='am6' and meta['sample_rate']==24000
shutil.copy2(hf_hub_download(model_repo,'LICENSE',revision=model_rev),out/'AM6-UPSTREAM-LICENSE.txt')
if (Path(demo)/'LICENSE').exists():shutil.copy2(Path(demo)/'LICENSE',out/'AM6-FRONTEND-LICENSE.txt')
opts=ort.SessionOptions();opts.intra_op_num_threads=2
sess=ort.InferenceSession(model,opts,providers=['CPUExecutionProvider'])
phrase='مَرْحَبًا بِكُمْ فِي مَتْجَرِنَا.'
# Inspect the pinned frontend and inventory rather than guessing its token IDs.
import inspect
print('PHONEMIZE SOURCE:',inspect.getsource(phonemize))
print('META:',json.dumps(meta,ensure_ascii=False))
original=phonemize(expand_numbers(phrase))
print('ORIGINAL:',repr(original),list(original.ids),list(original.stress))
# A fully vocalized sentence must bypass automatic vowel prediction if the API supports it.
sig=inspect.signature(phonemize)
kwargs={}
for key in ('diacritize','use_diacritizer','auto_diacritize','auto_tashkeel'):
 if key in sig.parameters:kwargs[key]=False
if kwargs:
 print('MANUAL DIACRITIZATION OPTIONS:',kwargs)
 p=phonemize(phrase,**kwargs)
else:
 # Discover the direct diacritizer used by phonemize and replace only that step for this fixed phrase.
 import re
 source=inspect.getsource(phonemize)
 names=[name for name,value in phonemize.__globals__.items() if callable(value) and re.search(r'diacrit|tashkeel',name,re.I) and re.search(r'\b'+re.escape(name)+r'\s*\(',source)]
 if len(names)!=1:
  print('DIACRITIZER CANDIDATES:',names)
  raise RuntimeError('Cannot safely bypass automatic vowels; inspect source above')
 name=names[0]
 saved=phonemize.__globals__[name]
 try:
  phonemize.__globals__[name]=lambda text,*args,**kwargs:text
  p=phonemize(phrase)
 finally:phonemize.__globals__[name]=saved
 print('MANUAL DIACRITIZATION BYPASS:',name)
print('MANUAL TOKENS:',repr(p),list(p.ids),list(p.stress))
# A new candidate is for listening, not automatic publication.
print('TARGET:',phrase)

assert 0<len(p.ids)<=meta['max_tokens']-12
one=lambda v:np.array([v],dtype=np.float32)
audio,_=sess.run(None,{'tokens':np.array([list(p.ids)],dtype=np.int64),'stress':np.array([list(p.stress)],dtype=np.int64),'voice':np.array([1],dtype=np.int64),'speed':one(1),'pitch_shift':one(0),'pitch_range':one(1)})
a=np.asarray(audio).reshape(-1)
assert a.size>2400 and a.size<24000*12 and np.isfinite(a).all() and np.abs(a).max()>0.001
a=a*min(1,.91/np.abs(a).max())
with wave.open(str(out/'store-welcome-candidate.wav'),'wb') as f:
 f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000);f.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
print('PASS AM6: duration',a.size/24000,'seconds, voice am6, 24kHz')
