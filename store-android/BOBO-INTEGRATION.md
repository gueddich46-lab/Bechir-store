# BECHIR Store 2.1.8 — private review only

The requested branch initially pointed at the old main tree (`8fcb60e97dde8224c0b9b15ff1021fc8a50616bc`). This work imports the Android source from the published 2.1.7 tag `0f7f6e83ab93250fef0830c115e4e66d5b3764f6`, preserving the exact official APK's bundled catalog metadata (`3f8c423c1dc8e88100384a363b1606f148ff7c503530daf60ee61a6d0f647e2a`). Both original commits remain recoverable. No other branch, release or catalog is intentionally changed.

- Approved purple SVG renderer, original unified eye geometry, 25 expressions and six locomotion choices, real transfer state and update signals, introductory robot then B then the robot in the same header slot.
- Existing native download, installation, uninstall, signature checks, catalog fallback and live catalog URL retained. No fake download completion. Voice is opt-in with original Arabic vocalization dictionary and offline native Arabic TTS if installed. No microphone permission or network access added.
- Animation idle at approximately 24 frames/s, paused in background, reduced-motion support; native screen starts with new static artwork and transitions into web animation. Existing B launcher is unchanged. Actual battery use, audio, phone/tablet interactions and Android installer need hardware verification.
- Build is a signed candidate only; official package com.bechir.store, version code 21 (2.1.8), same permanent signer required. CI compares the original APK and new one; no release/publish step.

## 2.1.9 — larger BO-BO only

Starting from signed 2.1.8 review commit `3f07711d04ef752133476bb0bc17523c73077177`, enlarged the responsive header/floating mascot from 54×58 to 64×75 on narrow phones, 72×84 on typical phones, and 88×103 on tablets. The vector renderer, eye paths, colors, movements, transfer logic, voice, launcher B, catalog and package remain unchanged. The native startup artwork is rendered losslessly at 672×786 from the same approved SVG, with a larger but viewport-limited intro. Tests check the header does not cover search at narrow, standard, landscape and tablet dimensions. Signed candidate code 22 only; no publication.

## 2.1.10 — BO-BO name and refined entrance

Parent 2.1.9 `110ba275e99625d614aab4c1e1abb5bfcf37c0da`. Add a restrained centered purple BO-BO label below the header mascot, visible only in its home slot; keep exact responsive mascot dimensions and SVG/vector art. Intro: centered character and name, subtle purple radial halo following light/dark web theme, matching native white startup cover, smoother one-hop animation with same startup timing and reduced-motion handling. No B on entrance, no extra screen or delay. No other feature change. CI covers name and spatial alignment, prior download/robot tests, signer and package. Version code 23, no publication.

## 2.1.11 — BO-BO cloud and shine

Parent 2.1.10 `adbff431898cc8808e37ecc7ceb0f389e80cf471`. Owner requested replacing decorative BO-BO captions with a little floating cloud and improving quality, shine and detail. The cyan-to-purple cloud is vector art in the very same animated bot transform, not a separate image or timer. Highlighted glass and metallic contours, brighter rim and antenna detail; unified eye paths, size breakpoints, forms, timings, voice, transfer logic, prior entrance halo and official B retained. Removed only the decorative name below the mascot on home/intro (identity and accessibility labels stay); compact header restored. Native splash raster regenerated, 672×786 lossless from same updated SVG. Browser tests verify cloud inside bot and no captions at five device sizes with unchanged old download tests. Signed review version code24, no publication.

## 2.1.12 — floating cloud depth and clean header

Parent 2.1.11 `ff49667357d6c0607896844bcf9879c0c371e96f`. Phone photo showed flat cloud crossing header divider. Owner approved fluffy asymmetric depth and a small trailing wisp; requested removing that divider entirely. Refined only the cloud vector with gradient-shaded puffs/curved lobes, retained character paths, performance scheduler and all modes, shifted docked art 10 CSS pixels up with 4px extra slot clearance, removed lower border on home header only. Updated lossless exact native SVG raster. Tests sample four positions per five viewports to confirm cloud clearance and assert header border absent, preserving all existing checks. Signed review code25 (2.1.12), no publication.

## 2.1.13 — signature luminous flight

Parent 2.1.12 `f92b0cb9c835c958d5c18d8d9a5a82d79aed6469` preserved. Owner approved replacing the cloud with cyan light and three energy rings below the mascot, inspired by his supplied picture. Same approved eyes, body contours/metal and glass, sizes, clean header, startup halo and all store features. The decorative jet is in the same SVG group: calm glow at rest, stronger and angled opposite horizontal movement on existing travel, stronger during jump/intro, then smoothly back to idle. Existing frame scheduler only, no extra animation loops or filters; reduced motion stays calm. Static native artwork lossless same SVG at 672×786. CI tests flight power and direction, idle reset, no cloud, 5 viewport clearance, old behaviors and signing. Maven 429 retries bounded without bypassing lint. Signed review 2.1.13/code26, no publication.

## 2.1.14 — polished B-to-BO-BO handoff

Parent 2.1.13 `c6c692fa4cc82cbed369a6b8c963fc4cff48584f`. On phone owner confirmed light/fluid store and requested just the B-to-BO-BO transition more professional. B stays visible briefly after intro; shrinks/fades, BO-BO gently emerges in the same reserved slot in 400ms, with existing energy glow briefly boosting, settling to idle. No additional screen or pause, no change to SVG, app icon, catalog, dimensions, or features. Reduced-motion mode swaps without animated effect; entry effect runs once and clears before subsequent gestures. CI checks B visible first, one transition (none in reduced motion), preserves prior five viewport/flight/download checks. Version code27, signed review only.
