"""Verify the update against the actual permanently signed official APK."""
import json, re, subprocess, sys, zipfile
from pathlib import Path

BASE = "8eff667fde02de2af10c3322cb60edad73a5855b"
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "store-android/app/src/main/assets"
HTML_PATH = "store-android/app/src/main/assets/index.html"
MANIFEST = ASSETS.parent / "AndroidManifest.xml"

def base_bytes(path):
    return subprocess.check_output(["git", "show", BASE + ":" + path], cwd=ROOT)

def strip_section(s, start, end):
    i = s.index(start)
    j = s.index(end, i + len(start))
    return s[:i] + "<WAVE-SECTION>" + s[j:]

def normalized(s, new):
    s = strip_section(s, "/* BECHIR native transfer experience", "</style>")
    s = strip_section(s, "function closeDetails(", "q('dialogClose').onclick")
    s = strip_section(s, "// A single rounded stroke" if new else "function paintDownload(){", "function nativeAction(")
    if new:
        marker = '<canvas class="transfer-wave" id="transferWave" aria-hidden="true"></canvas>'
        assert s.count(marker) == 1
        s = s.replace(marker, "")
    return s

def verify_source():
    old = base_bytes(HTML_PATH).decode("utf-8")
    new = (ROOT / HTML_PATH).read_text(encoding="utf-8")
    assert normalized(old, False) == normalized(new, True), "Changes outside wave UI"
    apps = lambda s: re.search(r"const apps=(\[.*?\]);", s, re.S).group(1)
    assert apps(old) == apps(new), "Bundled catalog changed"
    assert len([a for a in json.loads(apps(new)) if not a.get("archived")]) == 16
    files = set(subprocess.check_output(["git", "diff", "--name-only", BASE, "HEAD"], cwd=ROOT, text=True).splitlines())
    allowed = {HTML_PATH, "store-android/app/build.gradle", "store-android/download-wave.test.cjs", "store-android/verify_official_flow.py", "store-android/OFFICIAL-FLOW.md", ".github/workflows/store-official-flow.yml", ".github/workflows/build-bechir-store-apk.yml"}
    assert files <= allowed, files - allowed
    assert MANIFEST.read_bytes() == base_bytes("store-android/app/src/main/AndroidManifest.xml")
    print("PASS: exact official source, no native code, permission, launcher or catalog changes.")

def restore(official_apk):
    with zipfile.ZipFile(official_apk) as original:
        assert original.read("assets/index.html") == base_bytes(HTML_PATH), "Prior signed APK did not match official source"
        meta = original.read("assets/catalog-meta.json")
    records = json.loads(meta)
    assert records and records["15"]["package"] == "com.bechir.live.iconpreview"
    packages = sorted({m["package"] for m in records.values()})
    assert all(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+", p) for p in packages)
    (ASSETS / "catalog-meta.json").write_bytes(meta)
    marker = "<!-- VERIFIED_CATALOG_QUERIES -->"
    xml = MANIFEST.read_text(encoding="utf-8")
    assert xml.count(marker) == 1
    xml = xml.replace(marker, '<queries><intent><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent>' + "".join('<package android:name="' + p + '"/>' for p in packages) + "</queries>")
    MANIFEST.write_text(xml, encoding="utf-8")
    print("PASS: exact signed official APK catalog metadata preserved; original manifest queries reconstructed.")

def verify_apk(official_apk, candidate, old_badging, new_badging):
    extract_icons = lambda path: set(re.findall(r"^application-icon-[0-9]+:'([^']+)'", Path(path).read_text(encoding="utf-8"), re.M))
    old_icons, new_icons = extract_icons(old_badging), extract_icons(new_badging)
    assert old_icons and old_icons == new_icons
    with zipfile.ZipFile(official_apk) as old, zipfile.ZipFile(candidate) as new:
        old_assets = {p for p in old.namelist() if p.startswith("assets/")}
        new_assets = {p for p in new.namelist() if p.startswith("assets/")}
        assert old_assets == new_assets
        for p in old_assets - {"assets/index.html"}:
            assert old.read(p) == new.read(p), p
        for p in old_icons:
            assert old.read(p) == new.read(p), "Launcher icon changed"
        assert normalized(old.read("assets/index.html").decode(), False) == normalized(new.read("assets/index.html").decode(), True)
        assert new.read("assets/index.html") == (ROOT / HTML_PATH).read_bytes()
    print("PASS: actual APK icon bytes, catalog metadata and all non-wave assets identical to signed official 2.0.0.")

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "source":
        verify_source()
    elif mode == "restore":
        restore(sys.argv[2])
    elif mode == "apk":
        verify_apk(*sys.argv[2:])
    else:
        raise ValueError(mode)
