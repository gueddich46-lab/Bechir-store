"""Build-only exact Abqari AM6 voice pack; no inference runtime ships."""
import hashlib,json,os,re,shutil,subprocess,sys,tempfile,unicodedata,wave
from pathlib import Path
import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download,hf_hub_download
ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/'app/src/main/assets/am6'
SAMPLES=Path(os.environ.get('AM6_SAMPLE_DIR',str(ROOT/'build/am6-preview')))
RULES=json.loads((ROOT/'scripts/am6_phrases.json').read_text(encoding='utf-8'))
assert (RULES['voice'],RULES['voice_index'],RULES['model_revision'],RULES['frontend_revision'])==('am6',1,'8562a4e','e342d3b')
def name(text):
    key=re.sub(r'[\u064b-\u065f\u0670]','',unicodedata.normalize('NFC',text)).strip()
    return hashlib.sha256(key.encode('utf-8')).hexdigest()+'.ogg'
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def encode(audio,output):
    assert 0<audio.size<=24000*30 and np.isfinite(audio).all()
    peak=float(np.max(np.abs(audio)));assert peak>.001
    pcm=np.rint(audio/peak*.9*32767).astype('<i2')
    with tempfile.TemporaryDirectory() as d:
        wav=Path(d)/'clip.wav'
        with wave.open(str(wav),'wb') as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000);f.writeframes(pcm.tobytes())
        subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',str(wav),'-c:a','libopus','-b:a','32k','-vbr','on','-compression_level','10','-application','audio',str(output)],check=True)
    decoded=subprocess.check_output(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-i',str(output),'-f','s16le','-ac','1','-ar','24000','-'])
    decoded=np.frombuffer(decoded,dtype='<i2').astype(np.float32)/32768.
    assert abs(decoded.size-pcm.size)<=480 and np.max(np.abs(decoded))>=.08 and np.sqrt(np.mean(decoded**2))>=.007
    assert output.stat().st_size<150000
    return {'seconds':round(decoded.size/24000,3),'sha256':sha(output),'bytes':output.stat().st_size}
def main():
    demo=Path(snapshot_download(RULES['frontend_repo'],repo_type='space',revision=RULES['frontend_revision'],allow_patterns=['tiny_voca_ar/*','catt_tashkeel/*','LICENSE']))
    model=Path(hf_hub_download(RULES['model_repo'],'onnx/model.onnx',revision=RULES['model_revision']))
    meta=json.loads(Path(hf_hub_download(RULES['model_repo'],'onnx/model.json',revision=RULES['model_revision'])).read_text(encoding='utf-8'))
    license_path=Path(hf_hub_download(RULES['model_repo'],'LICENSE',revision=RULES['model_revision']))
    assert meta['sample_rate']==24000 and meta['voices'][1]=='am6'
    maximum=meta['max_tokens']-12
    sys.path.insert(0,str(demo))
    from catt_tashkeel import CATTEncoderDecoder
    from tiny_voca_ar.text import phonemize
    from am6_mobile_frontend import prepare,preserve_written_marks
    catt=CATTEncoderDecoder()
    encoder,decoder=catt.encoder_session,catt.decoder_session
    options=ort.SessionOptions();options.intra_op_num_threads=2
    session=ort.InferenceSession(str(model),options,providers=['CPUExecutionProvider'])
    class Bridge:
        # Exact tested greedy mobile CATT decoder, compared to upstream for every input.
        def predict(self,data):
            src=np.array([json.loads(data)],dtype=np.int64);n=src.shape[1]
            assert 2<=n<=256
            mask=(src!=0)[:,None,:,None] & (src!=0)[:,None,None,:]
            enc=encoder.run(None,{'src':src,'src_mask':mask})[0]
            target=np.array([[1]],dtype=np.int64)
            for i in range(1,n):
                tm=(target!=0)[:,None,:,None] & (target!=0)[:,None,None,:] & np.tril(np.ones((i,i),dtype=bool))
                cross=(target!=0)[:,None,:,None] & (src!=0)[:,None,None,:]
                pred=decoder.run(None,{'trg':target,'enc_src':enc,'trg_mask':tm,'src_trg_mask':cross})[0]
                token=np.argmax(pred[:,-1,:],axis=1);token=np.where(src[:,i]==3,3,token)
                target=np.concatenate([target,token[:,None]],axis=1)
            assert np.array_equal(target,catt._process_batch(src))
            return json.dumps(target[0].tolist())
    bridge=Bridge()
    expected=phonemize('القراءة مفتاح المعرفة')
    assert json.loads(prepare('القراءة مفتاح المعرفة',bridge,maximum))==[{'tokens':list(expected.ids),'stress':list(expected.stress)}]
    assert preserve_written_marks('كَتَبَ','كُتِبَ')=='كَتَبَ'
    assert preserve_written_marks('علّم','عَلَمَ')=='عَلَّمَ'
    assert json.loads(prepare('عَلَّمَ',bridge,maximum))!=json.loads(prepare('عُلِّمَ',bridge,maximum))
    assert json.loads(prepare('كَتَبَ',bridge,maximum))!=json.loads(prepare('كُتِبَ',bridge,maximum))
    if PACK.exists():shutil.rmtree(PACK)
    PACK.mkdir(parents=True);SAMPLES.mkdir(parents=True,exist_ok=True)
    shutil.copy2(license_path,PACK/'UPSTREAM-LICENSE.txt')
    shutil.copy2(demo/'catt_tashkeel/LICENSE',PACK/'CATT-LICENSE.txt')
    shutil.copy2(demo/'LICENSE',PACK/'FRONTEND-LICENSE.txt')
    models=demo/'catt_tashkeel/onnx_models/ed_model'
    info={'voice':'am6','voice_index':1,'sample_rate':24000,'speed':1,'pitch_shift':0,'pitch_range':1,
          'model_repository':RULES['model_repo'],'model_revision':RULES['model_revision'],
          'frontend_repository':RULES['frontend_repo'],'frontend_revision':RULES['frontend_revision'],
          'model_sha256':sha(model),'catt_encoder_sha256':sha(models/'encoder.onnx'),'catt_decoder_sha256':sha(models/'decoder.onnx'),
          'notice':'Synthetic Arabic speech generated at build time from Tiny Voca Arabic v2.1 and CATT, Apache-2.0. No model or audio recording of a real person is bundled.','clips':{}}
    for i,row in enumerate(RULES['phrases']+[RULES['fallback']]):
        chunks=[]
        for p in json.loads(prepare(row['synthesis'],bridge,maximum)):
            assert 0<len(p['tokens'])<=maximum and len(p['tokens'])==len(p['stress'])
            f=lambda x:np.array([x],dtype=np.float32)
            audio=session.run(None,{'tokens':np.array([p['tokens']],dtype=np.int64),'stress':np.array([p['stress']],dtype=np.int64),'voice':np.array([1],dtype=np.int64),'speed':f(1),'pitch_shift':f(0),'pitch_range':f(1)})[0].reshape(-1)
            assert audio.size>2400 and np.isfinite(audio).all() and np.max(np.abs(audio))>.001
            if chunks:chunks.append(np.zeros(2880,dtype=np.float32))
            chunks.append(audio.astype(np.float32))
        filename=name(row['text']) if 'text' in row else 'fallback.ogg'
        assert filename not in info['clips']
        info['clips'][filename]=encode(np.concatenate(chunks),PACK/filename)
        if i==0:shutil.copy2(PACK/filename,SAMPLES/'BO-BO-AM6-GREETING.ogg')
        if i==13:shutil.copy2(PACK/filename,SAMPLES/'BO-BO-AM6-COMPLETE.ogg')
        print(f"AM6 {i+1}/44: {info['clips'][filename]['seconds']} s, {info['clips'][filename]['bytes']} bytes",flush=True)
    assert len(info['clips'])==44
    size=sum(x['bytes'] for x in info['clips'].values());assert size<1000000,('voice pack too large',size)
    (PACK/'manifest.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('PASS exact AM6/CATT: 44 decoded and checked speech clips,',size,'bytes')
if __name__=='__main__':main()
