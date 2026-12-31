from pathlib import Path
import json,hashlib,wave
from PIL import Image
from pilot import Tank
def read(folder):
 t=Tank();rows=[]
 for line in (folder/'trace.jsonl').read_text().splitlines():
  rec=json.loads(line);t.apply(rec['op'])
  p=folder/('%02d.png'%rec['frame'])
  assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256']
  t.check(Image.open(p))
  assert rec['events']==t.events and t.level==rec['litres'] and t.served==rec['served'] and t.spill==rec['spill']
  peak=rec.pop('peak')
  if rec['op']=='s':
   with wave.open(str(p.with_suffix('.wav'))) as w:
    assert w.getnframes()>21000 and 1000<peak<6500
  rows.append(rec)
 assert len(rows)==22 and rows[12]['spill']==20 and rows[-1]['win']
 return rows
assert read(Path('evidence'))==read(Path('check/evidence'))
print('Both runs match across 22 actions and frames, including alarm, spill and recovery.')
