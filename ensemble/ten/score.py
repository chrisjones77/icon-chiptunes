"""Tempo-map MIDI to guest note events. Build pitch-indexed samples, never an instrument backing track."""
import sys,struct,wave,json,zipfile,hashlib
from pathlib import Path
from collections import defaultdict,deque
from io import BytesIO
import numpy as np
from scipy.signal import resample_poly
import mido
root=Path(__file__).resolve().parents[1]
b=root/'build/ten'
parts=json.loads((b/'parts.json').read_text())
archive=Path(sys.argv[1])
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='ad846fc5998c5ca57ce9c1d39750d9a74e3fd11ba4d972aa9cedf248c36c8369'
src=zipfile.ZipFile(archive)
rate=6400
def notes(data):
    t=0
    on=defaultdict(deque)
    result=[]
    for e in mido.MidiFile(file=BytesIO(data)):
        t+=e.time
        if e.type not in ('note_on','note_off'):continue
        key=e.channel,e.note
        if e.type=='note_on' and e.velocity:on[key].append((t,e.velocity))
        elif on[key]:
            start,vel=on[key].popleft()
            result.append((round((start+.20)*rate),max(1,round((t-start)*rate)),e.note,vel))
    assert not any(on.values())
    return sorted(result)
def make_sample(pitch,events,audio,role):
    # Project a sounding note onto its harmonic series at the original MIDI pitch.
    # Keep harmonics and phase from the strongest supported occurrence.
    f=440*2**((pitch-69)/12)
    hits=[e[0] for e in events if e[2]==pitch]
    drum=role in ('Drums','Percussion')
    candidates=np.array([audio[s:s+960] for s in hits if s+960<len(audio)])
    if not len(candidates):
        candidates=np.array([np.pad(audio[hits[-1]:],(0,960))[:960]])
        hits=hits[-1:]
    t=np.arange(960)/rate
    harmonics=np.arange(1,min(17,int(2950/f)+1))
    ph=np.exp(-2j*np.pi*f*harmonics[:,None]*t)
    coeff=(candidates*np.hanning(960))@ph.T
    if drum:
        # Separate high, mid and low kit attacks using the MIDI drum key.
        freq=np.fft.rfftfreq(960,1/rate)
        lo,hi=(25,155) if pitch in (35,36) else (200,1400) if pitch in (38,39,40,47,48) else (1200,3100)
        band=(freq>=lo)&(freq<=hi)
        j=np.argmax(np.mean(abs(np.fft.rfft(candidates))[:,band],axis=1))
        segment=audio[hits[j]:hits[j]+5120]
        spectrum=np.fft.rfft(segment,n=5120)
        freq=np.fft.rfftfreq(5120,1/rate)
        spectrum*=np.where((freq>=lo)&(freq<=hi),1,.18)
        sample=np.fft.irfft(spectrum)*np.exp(-np.arange(5120)/520)
        sample[:10]*=np.linspace(0,1,10)
    else:
        energy=np.abs(coeff)
        j=np.argmax((energy[:,0]+.38*energy[:,1:4].sum(axis=1))**2/(1+candidates.std(axis=1)))
        weights=coeff[j].copy()
        weights[1:]*=.72/np.sqrt(harmonics[1:]/2)
        weights[0]=np.exp(1j*np.angle(weights[0]))*max(np.abs(weights[0]),np.max(abs(weights))*.9,1.)
        # The last 2560 samples repeat. Settle onto an integral number of cycles.
        u=np.arange(5120)/rate
        cycles=f*np.minimum(u,.4)+round(.4*f)/.4*np.maximum(0,u-.4)
        sample=np.real(weights@np.exp(2j*np.pi*harmonics[:,None]*cycles))
        decay={'Bass':.52,'Guitar':.14,'Keyboard':.18,'Synth':.47,'Brass':.8,'FX':.09}[role]
        sample*=np.minimum(1,u/.004)*(.13+.87*np.exp(-np.minimum(u,.4)/decay))
    return np.rint(sample*(119/max(1e-9,np.max(abs(sample))))).astype('i1'),hits[j]
for i,part in enumerate(parts):
    if i<2:continue
    name=part['name']
    parts[i]=part=dict(name=name,node=part['node'])
    key=f'The Pipe Says Who (SCADA Chiptune) ({name})'
    events=notes(src.read(key+'.mid'))
    with wave.open(src.open(key+'.wav')) as w:
        x=resample_poly(np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).mean(axis=1),2,15)
    keys=sorted({e[2] for e in events})
    sounds=[]; cuts={}
    for p in keys:
        s,a=make_sample(p,events,x,name)
        sounds.append(s)
        cuts[p]=a/rate
    assert len(sounds)<=50
    for j in range(5):
        data=b''.join(s.tobytes() for s in sounds[j*10:j*10+10])
        (b/f'm{i}{j}').write_bytes(data.ljust(51200,b'\0'))
    def duration(d):
        return 1088 if name in ('Drums','Percussion') else max(64,d)
    ref=np.zeros(3304*320+32768)
    voices=np.zeros(len(ref),'i2')
    def compile_events(attenuation):
        ref.fill(0);voices.fill(0)
        out=bytearray()
        for a,d,p,v in events:
            n=keys.index(p)
            vel=max(1,round(attenuation*v))
            length=duration(d)
            assert a<3304*320 and length<=32767
            out.extend(struct.pack('<HHHBB',a//320,a%320,length,n,vel))
            raw=np.resize(sounds[n][2560:],max(0,length-5120))
            wavelet=np.r_[sounds[n][:length],raw].astype(float)
            wavelet[-32:]=np.trunc(wavelet[-32:]*np.arange(32,0,-1)/32)
            ref[a:a+length]+=wavelet*vel
            voices[a:a+length]+=1
        return out
    data=compile_events(1.)
    if np.max(abs(ref))>27000:data=compile_events(26000/np.max(abs(ref)))
    assert np.max(abs(ref))<32000 and voices.max()<=20 and len(data)<=24000
    (b/f'm{i}5').write_bytes((data+b'\xff'*8).ljust(24576,b'\0'))
    ref=ref[:3304*320]
    ref.astype('<i2').tofile(b/f'midi{i}.pcm')
    part.update(events=len(events),keys=keys,shots=cuts,peak_voices=int(voices.max()),scale=float(ref.std()/x.std()),source='MIDI')
    print(name,len(events),len(keys),voices.max(),ref.std(),x.std(),flush=True)
(b/'score.json').write_text(json.dumps(parts,indent=2))
