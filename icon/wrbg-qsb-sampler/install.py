from pathlib import Path
import subprocess,shutil
disk=Path('build/QSB-Sampler.img')
if disk.exists(): raise FileExistsError(disk)
shutil.copyfile('../wrbg-qsb/dist/Quantize-Something-Blue-ICON2.img',disk)
def run(*args):
    return subprocess.check_output(['../../target/release/icon-cli','disk',disk,*args],text=True)
for file in ('score','bass','harmony','gain','samp','keys','low','pipe'):
    src=Path('build')/file
    dest='/qsb/'+('play' if file=='pipe' else file)
    run('put',src,dest,'--replace')
    if file=='pipe':run('chmod',dest,'rwaem','r--e-','r--e-')
    run('get',dest,'build/readback')
    assert Path('build/readback').read_bytes()==src.read_bytes()
assert 'kit' not in run('ls','/qsb')
result=run('check')
assert '; clean' in result
print(result)
