"""Resolve sustained vocal pitches from Suno's isolated WAV on the native score clock."""
from pathlib import Path
import json
import librosa
import numpy as np
from scipy.signal import resample_poly
from scipy.io import wavfile
root=Path(__file__).resolve().parent
sr,pcm=wavfile.read(root/'assets/Vocals.wav')
sr2=12000
x=resample_poly(pcm.mean(axis=1)/32768,1,sr//sr2)
f,voiced,prob=librosa.pyin(x,fmin=82,fmax=800,sr=sr2,frame_length=768,hop_length=120)
# The retained reference recording is 23 ms later than the Suno WAV.
out=[]
for k in range(3304):
    i=round((k*.05+.025-.023)*100)
    sl=slice(max(0,i-1),i+2)
    ns=librosa.hz_to_midi(f[sl])
    good=voiced[sl] & (prob[sl]>.55)
    if good.sum()>=2 and np.ptp(ns[good])<.8:
        out.append(round(float(np.median(ns[good]))))
    else: out.append(0)
(root/'build/vocal-pitches.json').write_text(json.dumps(out))
