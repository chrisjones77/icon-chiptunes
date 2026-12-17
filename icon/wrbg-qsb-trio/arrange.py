"""Render only Suno Synth, Keyboard and Bass into 50 ms guest lanes."""
from pathlib import Path
import json,subprocess
import mido
import numpy as np

ticks=4329
def select(name,lo,hi):
    # The measured Suno MIDI and audio offsets against the released cut differ.
    base=Path('assets')/name
    pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',base.with_suffix('.mp3'),'-ac','1','-ar','8000','-f','f32le','-']),'<f4')
    windows=np.lib.stride_tricks.sliding_window_view(np.pad(pcm,(376+120,1600)),640)[::400][:ticks]
    bins=np.rint(440*2**((np.arange(lo,hi)-69)/12)*2048/8000).astype(int)
    spectrum=abs(np.fft.rfft(windows*np.hanning(640),2048))[:,bins]
    velocity=np.zeros_like(spectrum)
    live={}
    time=.327
    for m in mido.MidiFile(base.with_suffix('.mid')):
        time+=m.time
        if m.type not in ('note_on','note_off') or not lo<=m.note<hi:continue
        key=(m.channel,m.note)
        if key in live:
            a,v=live.pop(key)
            z=max(a+1,round(time*20))
            velocity[a:z,m.note-lo]=v
        if m.type=='note_on' and m.velocity:
            live[key]=round(time*20),m.velocity
    strength=np.sqrt(velocity)*spectrum
    line=np.zeros(ticks,'u1')
    for i,row in enumerate(strength):
        if i and line[i-1]:
            row[int(line[i-1])-lo]*=1.25
        if row.max()>1.5: line[i]=lo+row.argmax()
    return line

def runs(line):
    edges=np.r_[0,np.flatnonzero(np.diff(line))+1,len(line)]
    for a,z in zip(edges,edges[1:]):
        if line[a]:yield a,z,line[a]

synth=select('Synth',60,104)
keys=select('Keyboard',48,65)
low=select('Bass',20,48)
lead,answer,bass=np.zeros((3,ticks),'u1')
for a,z,p in runs(synth):
    if z-a>=2:lead[a:z]=p
for a,z,_ in runs((lead==0).astype('u1')):
    if z-a>=4:
        for i,j,p in runs(keys[a:z]):
            if j-i>=2:answer[a+i:a+min(j,i+6)]=p
next_free=0
for a,z,p in runs(low):
    if z-a>=2 and a>=next_free:
        stop=min(z,a+6)
        bass[a:stop]=p
        next_free=stop+1
assert not np.any((lead>0)&(answer>0))
report={}
for role,file,line,source in [('Synth','score',lead,synth),('Keyboard','harmony',answer,keys),('Bass','bass',bass,low)]:
    assert np.any(line) and np.all((line==0)|(line==source))
    report[role]=dict(attacks=len(list(runs(line))),active_ticks=int(np.count_nonzero(line)))
    line.tofile('build/'+file)
print(report)
Path('build/parts.json').write_text(json.dumps(report,indent=2))
