"""Compile R02 editorial cues and MIDI note-on flags. No picture or movie input."""
import json,sys,struct,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'build/opera'
out.mkdir(parents=True,exist_ok=True)
src=Path(sys.argv[1])
timeline=(src/'timeline.json').read_bytes()
assert hashlib.sha256(timeline).hexdigest()=='0aa4e5c866e0a845907c88fc397840528d41a92c3bf20ba14116b4707bbb5f2c'
score=json.loads(timeline)
assert score['trackId']=='49994749-b70b-4972-8c36-e62ab2c917e1'
assert json.loads((src/'release-receipt.json').read_text())['approvedCut']=='r02-aligned'
chapters=score['chapters']
assert len(chapters)==23 and chapters[-1]['end']==165.2
events=bytearray(3304)
count=0
for i in range(2,10):
    for t,at,length,key,velocity in struct.iter_unpack('<HHHBB',(root/f'build/ten/m{i}5').read_bytes()):
        if t==65535:break
        events[t]|=1<<(i-2)
        count+=1
assert count==7965
with (out/'cues.h').open('w') as f:
    print('static int cuts[]={'+','.join(str(round(c['start']*20)) for c in chapters)+',3304};',file=f)
    print('static unsigned char hits[3304]={',file=f)
    for i in range(0,len(events),24):print(','.join(map(str,events[i:i+24]))+',',file=f)
    print('};',file=f)
# Editorial metadata travels only with the optional offline chapter selector.
(out/'chapters.json').write_text(json.dumps([
    dict(name=c['scene'],action=c['action'],tick=round(c['start']*20))
    for c in chapters],indent=2))
