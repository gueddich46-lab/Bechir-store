# Official Store update 2.1.2
- Base: store-official-v10, 8eff667fde02de2af10c3322cb60edad73a5855b. Existing permanent official package com.bechir.store, label متجر بشير, 2.0.0 code 13.
- The previous 2.1.1 was built on the preview package com.bechir.store.test.v94preview, not the official Store. Do not migrate that identity. The 2.1.2 update raises the official code to 15 to distinguish it unambiguously.
- Transfer only the existing BECHIR Flow CSS, canvas and rendering hooks. Native Java, application manifest source, icon, approved bundled catalog, and public endpoint remain unchanged.
- CI obtains signed official 2.0.0 from run 50152640138 and separate preview 2.1.1 from run 50450213028. It restores exactly the original APK's generated catalog metadata and package queries, compares official name/package/version/signing certificate, checks launcher icon bytes and permission list, and tests the actual official UI using simulated DownloadManager states. No public release or catalog change.
- On-device update and actual download still require owner confirmation. Never uninstall the official app to install an update.
