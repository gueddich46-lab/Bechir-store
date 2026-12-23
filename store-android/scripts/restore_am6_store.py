"""Restore the exact, license-bearing AM6 audio from the tested 2.1.15 APK."""
from pathlib import Path
import hashlib,json,zipfile,re,shutil
root=Path(__file__).resolve().parents[1]
archive=root/'am6-pack.zip'
dest=root/'app/src/main/assets/am6'
def digest(b):return hashlib.sha256(b).hexdigest()
assert digest(archive.read_bytes())=='e4300cf89e12070762bd97ff198b37415d6d5eb328fb3da6ac123bfdfbfc6799', 'AM6 source archive changed'
with zipfile.ZipFile(archive) as z:
    manifest=z.read('manifest.json')
    assert digest(manifest)=='0e5921d2024a3b4cc32a640dbe1f68daae165c8837b4d0b6c820f7a289854d29'
    info=json.loads(manifest)
    names=set(info['clips'])|{'manifest.json','UPSTREAM-LICENSE.txt','CATT-LICENSE.txt','FRONTEND-LICENSE.txt'}
    assert len(names)==48 and len(z.namelist())==48 and set(z.namelist())==names
    assert all(re.fullmatch(r'[0-9a-f]{64}\.ogg|fallback\.ogg',n) for n in info['clips'])
    if dest.exists():shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for n in sorted(names):
        data=z.read(n)
        assert len(data)<150000
        if n in info['clips']:
            assert digest(data)==info['clips'][n]['sha256'] and len(data)==info['clips'][n]['bytes']
        (dest/n).write_bytes(data)
print('PASS exact previous 44 AM6 clips restored, no synthesis or runtime download')
