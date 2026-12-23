# BO-BO AM6 voice pack (2.1.16 review only)

Exact pinned synthetic male MSA voice chosen by the owner in Abqari 9.2.0: Tiny Voca Arabic v2.1, hand-selected AM6 index 1, CATT model, frontend rev e342d3b, model rev 8562a4e, original 24 kHz and settings speed 1, pitch shift 0, pitch range 1. This build never includes the network or inference runtime. The 43 existing fixed strings stay identical on-screen; their fully marked Arabic is synthesized and compressed during CI, plus the same-voice generic fallback for unknown future descriptions. Native optional playback stops on navigation/dismiss/disable, on audio-focus loss, in background, and on destruction. 2.1.16 adds a synchronized settings toggle and fixes immediate transfer completion alerts. The exact 2.1.15 AM6 audio pack is pinned at store-android/am6-pack.zip (same 44 clips and provenance, including licenses). No re-synthesis on routine builds; archive checked and expanded into app assets. Audio is synthetic; the upstream Apache-2.0 licenses and provenance SHA hashes are packaged.

Generate locally (Python 3.11, FFmpeg present): 
```sh
python -m pip install 'numpy<2' onnxruntime==1.22.0 huggingface_hub==0.34.4 tqdm
python store-android/scripts/restore_am6_store.py
python store-android/verify_am6_pack.py
```

No catalog, official release or branch merge. APK generation remains a signed review candidate.
