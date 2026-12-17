"""Export the actual three note grids and resident percussion triggers."""
from itertools import groupby
from pathlib import Path
import mido
root=Path(__file__).resolve().parent
m=mido.MidiFile(ticks_per_beat=500)
tempo=m.add_track("Suno full band / ICON2")
tempo.append(mido.MetaMessage("set_tempo",tempo=500000))
def lane(name,channel,program,events):
    t=m.add_track(name)
    t.append(mido.Message('program_change',channel=channel,program=program))
    last=0
    for a,b,n in events:
        t.append(mido.Message('note_on',channel=channel,note=n,velocity=80,time=a*50-last))
        t.append(mido.Message('note_off',channel=channel,note=n,velocity=0,time=(b-a)*50))
        last=b*50
for i,(name,f,pg) in enumerate([('Mandolin','score',105),('Upright bass','bass',32),('Guitar','harmony',25)]):
    k=0; events=[]
    for n,run in groupby((root/'build'/f).read_bytes()):
        end=k+len(list(run))
        if n: events.append((k,end,n))
        k=end
    lane(name,i,pg,events)
r=(root/'build/kit').read_bytes()[-3304:]
hits=[]; pipes=[]
for k,code in enumerate(r):
    if code in (1,4,6): hits.append((k,k+1,{1:36,4:37,6:42}[code]))
    if code>=7 and (code-7)%3==0: pipes.append((k,k+1,24+(code-7)//3))
lane('Pump, rim, brush',9,0,hits)
lane('Pipe strikes',3,14,pipes)
m.save(root/'dist/WRBG-Pipe-Suno-Full-Band.mid')
