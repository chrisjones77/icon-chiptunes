"""Build an independent boot disk. Never modify a mounted image."""
import os,sys,subprocess,shutil
from pathlib import Path
os.umask(0o077)
root=Path(__file__).resolve().parents[1]
b=root/'build/ten'
synth='--synth' in sys.argv
if synth or '--groove' in sys.argv:sys.argv.append('--lab')
wall=root/('build/synth' if synth else 'build/groove' if '--groove' in sys.argv else 'build/lab' if '--lab' in sys.argv else 'build/train' if '--train' in sys.argv else 'build/plant' if '--plant' in sys.argv else 'build/opera')
disk=Path(sys.argv[2])
with open(sys.argv[1],'rb') as src,disk.open('xb') as dest:
    shutil.copyfileobj(src,dest)
def cli(*args):
    return subprocess.check_output([root.parents[1]/'icon-emu/target/release/icon-cli','disk',disk,*args],text=True)
cli('mkdir','/pipe')
for i in range(10):
    if synth:
        path=f'/pipe/p{i}'
        f=wall/f'p{i}'
        cli('put',f,path)
        cli('get',path,wall/'check')
        assert f.read_bytes()==(wall/'check').read_bytes()
        continue
    for j in range(8 if i<2 else 6):
        f=b/(f's{i}{j}' if i<2 else f'm{i}{j}')
        path='/pipe/'+f.name
        cli('put',f,path)
        cli('get',path,b/'check')
        assert f.read_bytes()==(b/'check').read_bytes()
extra=[(wall/'player','pipe'),(wall/'video','video')]
if '--lab' in sys.argv:extra.append((wall/'top','top'))
if '--train' in sys.argv or '--lab' in sys.argv:extra.append((wall/'unit','unit'))
for f,name in extra:
    path='/pipe/'+name
    cli('put',f,path)
    if name in ('pipe','video','unit','top'):cli('chmod',path,'rwaem','r--e-','r--e-')
    cli('get',path,wall/'check')
    assert f.read_bytes()==(wall/'check').read_bytes()
status=cli('check')
print((10 if synth else 64)+len(extra),'verified',status[-180:])
assert '; clean' in status
