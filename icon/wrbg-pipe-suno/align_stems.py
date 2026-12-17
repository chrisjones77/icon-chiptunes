"""Measure Suno MIDI onset timing against the WAV paired with each lane."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from arrange_track import read_notes, ROOT
import sys
output={}
with ZipFile(sys.argv[1]) as archive:
 for name in ("Vocals","Backing Vocals","Bass","Synth","Keyboard","Guitar","Percussion","Drums"):
    filename=next(f for f in archive.namelist() if f.endswith("("+name+").wav"))
    rate,data=wavfile.read(BytesIO(archive.read(filename)))
    x=resample_poly(data.mean(axis=1),1,4)
    hop=round(rate/400)
    frames=np.lib.stride_tricks.sliding_window_view(x,512)[::hop]
    mag=np.log1p(np.abs(np.fft.rfft(frames*np.hanning(512)))/3000)
    novelty=np.maximum(0,np.diff(mag,axis=0)).mean(axis=1)
    midi=read_notes(ROOT/'assets'/(name+'.mid'))
    curve=np.zeros(len(novelty))
    for a,b,n,v in midi:
        k=round(a*100)
        if k<len(curve) and b-a>.025: curve[k]=max(curve[k],v)
    # The waveform window centre lies 256 samples after its start.
    offsets=range(-35,46)
    if not np.any(curve):
        output[name]=dict(seconds=None,correlation=None)
        continue
    scores=[np.corrcoef(np.roll(curve,d),novelty)[0,1] for d in offsets]
    d=offsets[np.argmax(scores)]/100+256/(rate/4)
    output[name]=dict(seconds=round(d,3),correlation=round(float(max(scores)),3))
print(output)
(ROOT/'build/alignment.json').write_text(json.dumps(output,indent=2))
