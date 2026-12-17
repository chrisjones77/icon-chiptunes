"""Export the arranged 50 ms grid as type-1 MIDI, retaining the source velocities."""
import mido,json
from pathlib import Path
song=mido.MidiFile(type=1,ticks_per_beat=480)
for channel,(name,events) in enumerate(json.load(open('build/parts.json')).items()):
 tr=song.add_track(name)
 if not channel:tr.append(mido.MetaMessage('set_tempo',tempo=500000))
 t=.327;v={}
 for msg in mido.MidiFile('assets/'+name+'.mid'):
    t+=msg.time
    if msg.type=='note_on' and msg.velocity:v[round(t*20),msg.note]=msg.velocity
 last=0
 for a,z,p in events:
    assert a>=last
    tr.append(mido.Message('note_on',channel=channel,note=p,velocity=v[a,p],time=48*(a-last)))
    tr.append(mido.Message('note_off',channel=channel,note=p,velocity=0,time=48*(z-a)))
    last=z
 tr.append(mido.MetaMessage('end_of_track',time=48*(4329-last)))
song.save('dist/QSB-Sampler.mid')
s=mido.MidiFile('dist/QSB-Sampler.mid')
assert abs(s.length-216.45)<.001
print([sum(m.type=='note_on' for m in tr) for tr in s.tracks])
