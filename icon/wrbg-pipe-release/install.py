"""Build a new disk from the verified robot band and read back the new player and film."""
from pathlib import Path
import hashlib, subprocess, re
root=Path(__file__).resolve().parent
base=root.with_name('wrbg-pipe-robot')/'dist/WRBG-Pipe-Robot-Band.img'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='abd4a91f7a8e5b27b53bb41544c3591cf632f7604b1aba1dda0c76f27d272f3a'
image=root/'dist/WRBG-Pipe-Release-Visuals.img'
if image.exists():raise FileExistsError(image)
subprocess.run(['cp','-c',base,image],check=True)
def disk(*args):return subprocess.check_output([root.parents[1]/'target/release/icon-cli','disk',image,*args],text=True)
n=int(re.search(r'#define MOVIE_BANKS (\d+)',(root/'build/movie.h').read_text())[1])
for name in ['pipe',*[f'movie{i}' for i in range(n)]]:
    src=root/'build'/name
    disk('put',src,'/pipe/'+name,*(['--replace'] if name=='pipe' else []))
    disk('chmod','/pipe/'+name,*(['rwaem','r--e-','r--e-'] if name=='pipe' else ['rwa-m','r----','r----']))
    check=root/'build/readback'
    disk('get','/pipe/'+name,check)
    assert src.read_bytes()==check.read_bytes()
report=disk('check')
assert '; clean' in report
print(report)
