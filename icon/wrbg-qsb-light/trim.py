"""Thin the Suno score while retaining its timeline and native patches."""
from pathlib import Path
import json
import mido
import numpy as np

def runs(line):
    edges=np.r_[0,np.flatnonzero(np.diff(line))+1,len(line)]
    for start,end in zip(edges,edges[1:]):
        if line[start]:
            yield start,end,line[start]

original=[np.fromfile(Path('assets')/name,'u1') for name in ('score','bass','harmony')]
lead,bass,answer=np.zeros_like(original)
for a,z,p in runs(original[0]):
    if z-a>=2:
        lead[a:z]=p
    elif a and z<len(lead) and original[0][a-1]==original[0][z]:
        lead[a]=original[0][z]
# Give the bass a release between attacks, especially in rapid runs.
next_free=0
for a,z,p in runs(original[1]):
    if z-a>=2 and a>=next_free:
        stop=min(z,a+6)
        bass[a:stop]=p
        next_free=stop+1
# Only answer in sustained gaps, leaving the first and last 50 ms open.
for a,z,_ in runs((lead==0).astype('u1')):
    if z-a>=6:
        for start,end,p in runs(original[2][a+1:z-1]):
            if end-start>=2:
                answer[a+1+start:a+1+min(end,start+5)]=p
bank=Path('assets/kit').read_bytes()
samples=np.frombuffer(bank[:40000],'<i2')
old=np.frombuffer(bank[40000:],'u1')
beat=np.zeros_like(old)
time=0
next_free=0
for msg in mido.MidiFile('assets/Drums.mid'):
    time+=msg.time
    if msg.type!='note_on' or not msg.velocity or msg.note not in (36,38):continue
    k=round((time+.327)*20)
    if next_free<=k<len(old) and old[k] and not (lead[k] and lead[k]!=lead[k-1]):
        beat[k]=old[k]
        next_free=k+6
Path('build/kit').write_bytes(np.round(samples*.42).astype('<i2').tobytes()+beat.tobytes())
for name,line in zip(('score','bass','harmony'),(lead,bass,answer)):
    line.tofile('build/'+name)
def stats(parts,rhythm):
    count=np.count_nonzero(parts,axis=0)
    return dict(attacks=[len(list(runs(x))) for x in parts],active_ticks=[int(np.count_nonzero(x)) for x in parts],
                three_parts=int(sum(count==3)),mean_voices=float(count.mean()),drum_hits=int(np.count_nonzero(rhythm)))
report=dict(before=stats(original,old),after=stats([lead,bass,answer],beat))
print(report)
Path('build/density.json').write_text(json.dumps(report,indent=2))
