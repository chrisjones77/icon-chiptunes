"""Install only on a new, private show image."""
from pathlib import Path
import os, sys, shutil, subprocess
os.umask(0o077)
root=Path(__file__).resolve().parent
base=Path(sys.argv[1])
image=Path(sys.argv[2])
with base.open('rb') as src, image.open('xb') as dst:
    shutil.copyfileobj(src,dst)
def disk(*args):
    return subprocess.check_output([root.parents[1]/'icon-emu/target/release/icon-cli','disk',image,*args],text=True)
disk('mkdir','/pipe')
robot=root.parent/'icon/wrbg-pipe-robot/build'
film=root.parent/'icon/wrbg-pipe-release/build'
assets=[root/'build/stage/build/pipe']+[robot/n for n in 'score bass harmony voice1 voice2 kit title rframes1 rframes2 rwaves rnoise'.split()]+[film/f'movie{i}' for i in range(25)]
for f in assets:
    path='/pipe/'+f.name
    disk('put',f,path)
    if f.name=='pipe':disk('chmod',path,'rwaem','r--e-','r--e-')
    check=root/'build/readback'
    disk('get',path,check)
    assert check.read_bytes()==f.read_bytes()
report=disk('check')
print(len(assets),'verified',report[-250:])
assert '; clean' in report
