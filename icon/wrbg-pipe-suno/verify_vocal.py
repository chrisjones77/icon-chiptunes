"""Compare both note grids to periodic pitch measured directly on Suno's lead WAV."""
import json
from pathlib import Path
import subprocess
import numpy as np
from scipy.signal import find_peaks
ROOT=Path(__file__).resolve().parent
rate=12000
pcm=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",str(ROOT/"assets/Vocals.wav"),"-ar",str(rate),"-ac","1","-f","f32le","-"]),"<f4")
new=(ROOT/"build/score").read_bytes()
old=(ROOT.with_name("wrbg-pipe-hero-band")/"build/score").read_bytes()
rows=[]
for k in range(len(new)):
    if 2172<=k<2277: continue
    j=round((k*.05+.025-.023)*rate)
    y=pcm[max(0,j-240):max(0,j+240)].astype(float)
    if len(y)!=480 or np.sqrt(np.mean(y**2))<.014: continue
    y-=np.mean(y)
    c=np.correlate(y,y,'full')[479:]
    en=np.r_[0,np.cumsum(y*y)]
    lag=np.arange(12,145)
    r=c[lag]/np.sqrt(np.maximum(1e-12,en[480-lag]*(en[-1]-en[lag])))
    peaks=find_peaks(r)[0]
    if not len(peaks): continue
    strong=peaks[r[peaks]>=max(.85,.96*r[peaks].max())]
    if not len(strong): continue
    ix=strong[0]; d=lag[ix]+.5*(r[ix-1]-r[ix+1])/(r[ix-1]-2*r[ix]+r[ix+1])
    pitch=69+12*np.log2(rate/d/440)
    if abs(pitch-round(pitch))>.38: continue
    rows.append([k,round(pitch)%12])
checks={}
for name,a,b in [('whole',0,165.2),('first',38.56,51.30),('second',72.42,85.92),('final',131.98,147.88),('title',47.64,48.70)]:
    subset=[(k,n) for k,n in rows if a<=k*.05+.025<b]
    checks[name]=dict(frames=len(subset),hero=sum(bool(old[k]) and old[k]%12==n for k,n in subset),suno=sum(bool(new[k]) and new[k]%12==n for k,n in subset))
print(json.dumps(checks,indent=2))
(ROOT/'build/vocal-check.json').write_text(json.dumps(checks,indent=2))
