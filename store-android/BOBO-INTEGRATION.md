# BECHIR Store 2.1.8 — private review only

The requested branch initially pointed at the old main tree (`8fcb60e97dde8224c0b9b15ff1021fc8a50616bc`). This work imports the Android source from the published 2.1.7 tag `0f7f6e83ab93250fef0830c115e4e66d5b3764f6`, preserving the exact official APK's bundled catalog metadata (`3f8c423c1dc8e88100384a363b1606f148ff7c503530daf60ee61a6d0f647e2a`). Both original commits remain recoverable. No other branch, release or catalog is intentionally changed.

- Approved purple SVG renderer, original unified eye geometry, 25 expressions and six locomotion choices, real transfer state and update signals, introductory robot then B then the robot in the same header slot.
- Existing native download, installation, uninstall, signature checks, catalog fallback and live catalog URL retained. No fake download completion. Voice is opt-in with original Arabic vocalization dictionary and offline native Arabic TTS if installed. No microphone permission or network access added.
- Animation idle at approximately 24 frames/s, paused in background, reduced-motion support; native screen starts with new static artwork and transitions into web animation. Existing B launcher is unchanged. Actual battery use, audio, phone/tablet interactions and Android installer need hardware verification.
- Build is a signed candidate only; official package com.bechir.store, version code 21 (2.1.8), same permanent signer required. CI compares the original APK and new one; no release/publish step.
