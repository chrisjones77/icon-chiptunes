"""Build an independent boot disk. Never modify a mounted image."""
import os,re,sys,subprocess,shutil
from pathlib import Path
os.umask(0o077)
root=Path(__file__).resolve().parents[1]
b=root/'build/ten'
wall=root/'build/wall'
disk=Path(sys.argv[2])
with open(sys.argv[1],'rb') as src,disk.open('xb') as dest:
    shutil.copyfileobj(src,dest)
def cli(*args):
    return subprocess.check_output([root.parents[1]/'icon-emu/target/release/icon-cli','disk',disk,*args],text=True)
cli('mkdir','/pipe')
for i in range(10):
    for j in range(8 if i<2 else 6):
        f=b/(f's{i}{j}' if i<2 else f'm{i}{j}')
        path='/pipe/'+f.name
        cli('put',f,path)
        cli('get',path,b/'check')
        assert f.read_bytes()==(b/'check').read_bytes()
extra=[(wall/'player','pipe'),(wall/'video','video')]
rows=re.findall(r'^\{([0-9U,]+)\},$',(wall/'tiles.h').read_text(),re.M)
assert len(rows)==6
for tile,row in enumerate(rows):
    for bank,size in enumerate(row.split(',')):
        path=wall/f'v{tile}{bank}'
        assert path.stat().st_size==int(size.rstrip('U'))
        extra.append((path,path.name))
for f,name in extra:
    path='/pipe/'+name
    cli('put',f,path)
    if name in ('pipe','video'):cli('chmod',path,'rwaem','r--e-','r--e-')
    cli('get',path,wall/'check')
    assert f.read_bytes()==(wall/'check').read_bytes()
status=cli('check')
print(64+len(extra),'verified',status[-180:])
assert '; clean' in status
