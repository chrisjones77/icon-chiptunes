"""Create and verify a private QSB disk in the build directory."""
from pathlib import Path
import shutil, subprocess
root=Path(__file__).resolve().parent
build=root/'build'
image=build/'QSB-ICON2.img'
if image.exists():raise FileExistsError(image)
shutil.copyfile(root.with_name('wrbg-pipe-hero')/'dist/WRBG-The-Pipe-Says-Who-Hero-Trio.img',image)
def disk(*args):
    return subprocess.check_output([root.parents[1]/'target/release/icon-cli','disk',image,*args],text=True)
disk('rm','/pipe')
disk('mkdir','/qsb')
for src,dest in [(build/'pipe','play'),(root/'qnx/run','run')]+[(p,p.name) for p in [build/'score',build/'bass',build/'harmony',*build.glob('movie[0-9]*')]]:
    opts=['--text'] if dest=='run' else []
    disk('put',src,'/qsb/'+dest,*opts)
    if dest in ('run','play'):disk('chmod','/qsb/'+dest,'rwaem','r--e-','r--e-')
    disk('get','/qsb/'+dest,build/'readback',*opts)
    assert src.read_bytes()==(build/'readback').read_bytes(),dest
report=disk('check')
assert '; clean' in report
print(report)
