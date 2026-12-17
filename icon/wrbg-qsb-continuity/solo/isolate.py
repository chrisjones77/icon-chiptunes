from pathlib import Path
import subprocess,shutil
b=Path('build')
d=b/'Lead.img'
assert not d.exists()
shutil.copyfile('../dist/QSB-Continuity.img',d)
def disk(*a):return subprocess.check_output(['../../../target/release/icon-cli','disk',d,*a],text=True)
for name in ['bass','harmony','score','play']:
 path='/qsb/'+name
 if name in ['bass','harmony']:
    (b/name).write_bytes(bytes(4329))
    disk('put',b/name,path,'--replace')
 disk('get',path,b/'check')
 assert (b/'check').read_bytes()==(Path('../build/pipe') if name=='play' else b/name).read_bytes()
assert '; clean' in disk('check')
