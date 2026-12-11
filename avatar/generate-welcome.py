"""Generate one fixed welcome phrase using the exact pinned AM6 voice used by Abqari."""
from pathlib import Path
import json, sys, shutil, wave
import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download, hf_hub_download
out=Path('audio');out.mkdir(exist_ok=True)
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
p=phonemize(expand_numbers(phrase))
assert 0<len(p.ids)<=meta['max_tokens']-12
one=lambda v:np.array([v],dtype=np.float32)
audio,_=sess.run(None,{'tokens':np.array([list(p.ids)],dtype=np.int64),'stress':np.array([list(p.stress)],dtype=np.int64),'voice':np.array([1],dtype=np.int64),'speed':one(1),'pitch_shift':one(0),'pitch_range':one(1)})
a=np.asarray(audio).reshape(-1)
assert a.size>2400 and a.size<24000*12 and np.isfinite(a).all() and np.abs(a).max()>0.001
a=a*min(1,.91/np.abs(a).max())
with wave.open(str(out/'store-welcome.wav'),'wb') as f:
 f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000);f.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
print('PASS AM6: duration',a.size/24000,'seconds, voice am6, 24kHz')
