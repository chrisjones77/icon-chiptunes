"""Encode the performed articulation into native MIDI-driven pulse and noise frames."""
from pathlib import Path
from collections import defaultdict, deque
import subprocess
import mido
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from scipy.ndimage import gaussian_filter1d, distance_transform_edt
from sklearn.cluster import MiniBatchKMeans

ROOT=Path(__file__).resolve().parent
SRC=ROOT.with_name("wrbg-pipe-suno")/"assets"
OUT=ROOT/"build"
RATE=12500
N=3304*4
TIME=(np.arange(N)+.5)/80

def melody():
    events=defaultdict(deque)
    pitch=np.zeros(N,dtype=int)
    weight=np.zeros(N)
    t=.223
    for msg in mido.MidiFile(SRC/"Vocals.mid"):
        t+=msg.time
        if msg.type not in ("note_on","note_off"): continue
        key=msg.channel,msg.note
        if msg.type=="note_on" and msg.velocity:
            events[key].append((t,msg.velocity))
        elif events[key]:
            a,v=events[key].popleft()
            if t-a<.025: continue
            ix=np.flatnonzero((TIME>=a)&(TIME<t)&(v>weight))
            pitch[ix]=msg.note
            weight[ix]=v
    distance,nearest=distance_transform_edt(pitch==0,return_indices=True)
    return pitch[nearest[0]],distance/80

def unit(x):
    return x/(np.linalg.norm(x,axis=1,keepdims=True)+1e-12)

def codebook(features,active,count):
    model=MiniBatchKMeans(count,random_state=91,n_init=3,batch_size=512)
    model.fit(features[active])
    return model.predict(features),np.maximum(model.cluster_centers_,0)

def tables(spec):
    # A causal minimum-phase pulse concentrates the glottal impulse at the
    # same phase across vowel changes, avoiding arbitrary phase reversals.
    cep=np.fft.irfft(np.log(np.maximum(spec,1e-5)),n=256)
    cep[:,1:128]*=2
    cep[:,129:]=0
    wave=np.fft.irfft(np.exp(np.fft.rfft(cep)),n=256)
    wave-=wave.mean(axis=1,keepdims=True)
    return wave

def quantize(wave):
    return np.rint(120*wave/(np.max(abs(wave),axis=1,keepdims=True)+1e-9)).astype('i1')

def main():
    pitch,dist=melody()
    sr,stereo=wavfile.read(SRC/"Vocals.wav")
    assert sr==48000
    x=resample_poly(stereo.mean(1)/32768,125,480)
    win=np.hanning(512)
    x=np.pad(x,(512,512))
    power=[]; periodic=[]; rms=[]
    for t in TIME:
        i=round((t-.023)*RATE)+256
        y=x[i:i+512]
        z=(y-y.mean())*win
        p=abs(np.fft.rfft(z,1024))**2
        power.append(p)
        rms.append(np.sqrt(np.mean(z*z)/np.mean(win*win)))
        r=np.correlate(z,z,'full')[511:]
        periodic.append(max(r[16:152])/(r[0]+1e-10))
    power=np.array(power)
    rms=np.array(rms)
    periodic=np.array(periodic)
    freq=np.fft.rfftfreq(1024,1/RATE)
    env=np.sqrt(gaussian_filter1d(power,6,axis=1))
    voicing=np.clip((periodic-.16)/.48,0,1)
    # Sibilants remain broadband even when the vowel below is periodic.
    high=np.clip((freq-2500)/1700,0,1)
    noiseenv=env*np.sqrt(1-voicing[:,None]*(1-.85*high))
    voicedenv=env*np.sqrt(voicing[:,None]*(1-.85*high))
    noise_frac=np.sqrt(np.sum(noiseenv**2,axis=1)/(np.sum(env**2,axis=1)+1e-12))
    voiced_frac=np.sqrt(np.maximum(0,1-noise_frac**2))
    f0=440*2**((pitch-69)/12)
    harmonics=np.arange(1,65)
    harm=np.array([np.interp(harmonics*f,freq,row,right=0) for f,row in zip(f0,voicedenv)])
    # Learn spectral shapes separately from amplitude to retain consonants.
    active=(rms>.003)&(dist<.35)&~((TIME>=108.6)&(TIME<113.85))
    vi,vc=codebook(unit(harm),active&(voiced_frac>.35),192)
    vs=np.zeros((192,129));vs[:,1:65]=vc
    vw=quantize(tables(vs))
    nf=np.linspace(0,RATE/2,33)
    nfenv=np.array([np.interp(nf,freq,row) for row in noiseenv])
    ni,nc=codebook(unit(nfenv),active&(noise_frac>.35),64)
    rng=np.random.default_rng(1979)
    ns=np.array([np.interp(np.linspace(0,RATE/2,129),nf,row) for row in nc])
    nw=quantize(np.fft.irfft(ns*np.exp(1j*rng.uniform(-np.pi,np.pi,ns.shape)),n=256))
    # Soft compression and a finite ceiling leave room for all three strings and kit.
    level=4400*np.minimum(1.24,(rms/.077)**.82)*np.clip((rms-.002)/.006,0,1)*active
    def gains(w,i,f,limit):
        wrms=np.sqrt(np.mean(w.astype(float)**2,axis=1))
        return np.rint(np.minimum(limit,level*f/(wrms[i]+1e-6))).astype('u1')
    frames=np.column_stack([vi,pitch,gains(vw,vi,voiced_frac,100),ni,gains(nw,ni,noise_frac,80)]).astype('u1')
    for name,arr in [('rwaves',vw),('rnoise',nw),('rframes1',frames[:N//2]),('rframes2',frames[N//2:])]:
        (OUT/name).write_bytes(arr.tobytes())
    assert np.all((pitch>=20)&(pitch<=103))
    print('Active frames',sum(np.any(frames[:,[2,4]],axis=1)),'of',N,'; note range',pitch.min(),pitch.max())
if __name__=='__main__': main()
