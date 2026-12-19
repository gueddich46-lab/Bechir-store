# BECHIR Wave
Development branch from the published store catalog revision 2; no changes to the live catalog, app icons, Android package or download/installer security.
- A continuous original blue–violet curved wave animates within the exact native progress width. The numeric percentage and downloaded bytes remain the existing DownloadManager values.
- Unknown size keeps the existing indeterminate indicator without an invented percentage; pause stops the wave; verified completion turns the fill green; failed downloads hide the track. Reduced-motion preference disables animations.
- CSS-only visual change to the bundled Android catalog page. Preserve old WebViews' solid bar fallback. Tests use the actual HTML and simulated native state/cancel, not a real transfer.
- Requires real Android testing and a separately approved signed release before replacing the current official store.

## Build compatibility
The CI build exposed a pre-existing mismatch: the bundled catalog still listed old Abqari while the published catalog revision 2 lists 9.1.0. This branch now bundles the exact revision-2 apps list without modifying the public endpoint. The build verifies all previously pinned APK hashes (LIVE and ABQARI) and retains those digests in the bundled metadata; the transfer-key rule preserves dynamically appended slots (17 onward) across the bundle update.

## 2.1.0 candidate
The candidate retains the previously signed Android applicationId and increments versionCode from 12 to 13. The build verifies the signing certificate against the exact prior signed workflow artifact from run 50144759958. No release or public catalog update is performed.

## 2.1.1 — BECHIR Flow
Owner feedback on the real 2.1.0 phone recording: the repeated wave had an abruptly clipped front. Replace it with a continuous canvas stroke with a rounded, gently moving head, calm tail and forward-propagating phase. The animation renders only the received DownloadManager progress (never draws past the newest percentage), interpolates the visual width between snapshots, caps rendering around 30 fps and at 2x pixel density, and stops when details close, the page is hidden, or transfer state pauses/completes. Reduced motion uses a static stroke; unknown total and unsupported canvas use the existing honest indeterminate/solid fallback. Tests check actual painted pixel extent and movement, mobile/tablet layout, paused/unknown/ready/failure/cancel and detail closing. The version increments to 2.1.1 (code 14); build compares its certificate with the signed 2.1.0 artifact from run 50448858790. No public catalog or deployment changes.
