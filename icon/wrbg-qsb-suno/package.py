from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import shutil,json,hashlib
b=Path('build')
d=Path('dist')
report=json.loads((b/'verification.json').read_text())
assert 'underruns=0' in report['guest'] and 'joined=1 faults=0 control=0' in report['guest']
assert report['shots']==57 and max(report['midpoint_rgb_errors'])<10
for src,dest in [('QSB-Suno.img','QSB-Suno.img'),('Quantize-Something-Blue-ICON2.mp4','QSB-Suno.mp4'),('verification.json','verification.json')]:
    shutil.copyfile(b/src,d/dest)
    assert (b/src).read_bytes()==(d/dest).read_bytes()
with ZipFile(d/'QSB-Suno-Source.zip','w',ZIP_DEFLATED) as z:
    for p in [*Path().glob('*.py'),Path('README.md'),*Path('assets').glob('*.mid'),*Path('assets').glob('*.mp3'),*Path('qnx').glob('*'),*Path('recorder').rglob('*'),*b.glob('*.h'),*b.glob('*.json'),*b.glob('*.txt'),b/'pipe',b/'kit',b/'score',b/'bass',b/'harmony',b/'reference.npz']:
        if p.is_file():z.write(p,Path('wrbg-qsb-suno')/p)
with ZipFile(d/'QSB-Suno-Source.zip') as z:assert z.testzip() is None
print(hashlib.sha256((d/'QSB-Suno.img').read_bytes()).hexdigest())
