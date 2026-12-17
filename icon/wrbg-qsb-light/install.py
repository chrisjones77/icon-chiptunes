import subprocess,shutil
from pathlib import Path
root=Path.cwd()
disk=root/'build/QSB-Light.img'
if disk.exists(): raise FileExistsError(disk)
shutil.copyfile('../wrbg-qsb/dist/Quantize-Something-Blue-ICON2.img',disk)
def run(*args):
    return subprocess.check_output(['../../target/release/icon-cli','disk',disk,*args],text=True)
for file in ('score','bass','harmony','kit','pipe'):
    src=root/'build'/file
    dest='/qsb/'+('play' if file=='pipe' else file)
    run('put',src,dest,*(['--replace'] if file!='kit' else []))
    if file=='pipe':run('chmod',dest,'rwaem','r--e-','r--e-')
    run('get',dest,'build/readback')
    assert Path('build/readback').read_bytes()==src.read_bytes()
result=run('check')
assert '; clean' in result
print(result)
