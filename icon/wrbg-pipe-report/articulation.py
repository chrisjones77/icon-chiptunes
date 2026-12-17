"""Preserve the title pitches and duration, lifting short consonant transitions."""
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfiltfilt
from scipy.ndimage import uniform_filter1d
ROOT=Path(__file__).resolve().parent
prior=ROOT.with_name('wrbg-pipe-robot')
source=np.fromfile(prior/'build/title','i1').astype(float)
out=[]
for x in np.split(source,[15000,30625]):
    high=sosfiltfilt(butter(3,[1200,5400],fs=12500,btype='band',output='sos'),x)
    envelope=np.sqrt(uniform_filter1d(x*x,101).clip(0))+1
    brightness=np.sqrt(uniform_filter1d(high*high,101).clip(0))/envelope
    # Raise quieter articulation and emphasize noise bursts relative to steady vowels.
    y=(x+(0.65+1.3*brightness)*high)*np.clip((38/envelope)**.35,.82,1.9)
    y*=np.sqrt(np.mean(x*x)/np.mean(y*y))
    out.append(np.clip(y.round(),-127,127).astype('i1'))
(ROOT/'build/title').write_bytes(np.concatenate(out).tobytes())
