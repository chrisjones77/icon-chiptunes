"""Reduce an absolute-time MIDI to three register-separated, 50 ms score lanes."""
from pathlib import Path
import sys
import mido
import numpy as np

def prepare(midi, seconds, out):
    ticks = round(seconds*20)
    strength = np.zeros((ticks,128))
    time = 0.
    active = {}
    for msg in mido.MidiFile(midi):
        time += msg.time
        if msg.type not in ('note_on','note_off') or msg.channel == 9:
            continue
        key = msg.channel,msg.note
        if key in active:
            start,velocity = active.pop(key)
            a = min(ticks,round(start*20))
            b = min(ticks,max(a+1,round(time*20)))
            strength[a:b,msg.note] = np.maximum(strength[a:b,msg.note],velocity)
        if msg.type=='note_on' and msg.velocity:
            active[key] = time,msg.velocity
    for name,low,high in [('bass',20,53),('harmony',53,65),('score',65,104)]:
        band = strength[:,low:high].copy()
        line = np.zeros(ticks,'u1')
        for i,row in enumerate(band):
            if row.max():
                # A small tie preference retains a sustained voice across overlaps.
                if i and line[i-1] and row[int(line[i-1])-low]:
                    row[int(line[i-1])-low] += 5
                line[i] = low+row.argmax()
        line.tofile(out/name)
        print(name, np.count_nonzero(line), 'active ticks of', ticks)
    return ticks

if __name__=='__main__':
    prepare(sys.argv[1],float(sys.argv[2]),Path(sys.argv[3]))
