# BO-BO AM6 voice pack (2.1.15 review only)

Exact pinned synthetic male MSA voice chosen by the owner in Abqari 9.2.0: Tiny Voca Arabic v2.1, hand-selected AM6 index 1, CATT model, frontend rev e342d3b, model rev 8562a4e, original 24 kHz and settings speed 1, pitch shift 0, pitch range 1. This build never includes the network or inference runtime. The 43 existing fixed strings stay identical on-screen; their fully marked Arabic is synthesized and compressed during CI, plus the same-voice generic fallback for unknown future descriptions. Native optional playback stops in background, on dismiss/disable, and on destruction. Audio is synthetic; the upstream Apache-2.0 licenses and provenance SHA hashes are packaged.

Generate locally (Python 3.11, FFmpeg present): 
```sh
python -m pip install 'numpy<2' onnxruntime==1.22.0 huggingface_hub==0.34.4 tqdm
python store-android/scripts/prepare_am6_store.py
python store-android/verify_am6_pack.py
```

No catalog, official release or branch merge. APK generation remains a signed review candidate.
