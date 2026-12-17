"""Cut and tune multisamples from the three Suno MP3s. No audio timeline on disk."""
import json,subprocess,mido
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
rate=12500
def hz(p):return 440*2**((p-69)/12)
B=Path('build')
parts=json.loads((B/'parts.json').read_text())
header=[]; manifest={}; gain=np.zeros(4329,'u1')
reference=np.zeros(4329*625)
for role,bank,limit,shift in [('Synth','samp',10,0),('Keyboard','keys',7,0),('Bass','low',5,4)]:
 notes=parts[role]
 x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i','assets/'+role+'.mp3','-ac','1','-ar',str(rate),'-f','f32le','-']),'<f4').astype(float)
 t=.327; midi={}
 for m in mido.MidiFile('assets/'+role+'.mid'):
    t+=m.time
    if m.type=='note_on' and m.velocity:midi[round(t*20),m.note]=m.velocity
 roots=sorted(set(p for a,z,p in notes))
 # Rank 300 ms excerpts by sustained spectral support near MIDI attacks.
 frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,(0,6000)),1250)[::625]
 spec=abs(np.fft.rfft(frames*np.hanning(1250),4096))
 sources=[]
 for (a,p),v in midi.items():
    if p not in roots or a<1 or a+10>=len(frames):continue
    k=hz(p)*4096/rate
    power=spec[a-1:a+5]
    strength=power[:,round(k)]
    quality=(strength/(power.max(axis=1)+.01))**.7*np.sqrt(strength)
    sources.append((float(np.mean(quality)*.6+np.min(quality)*.4),a,p))
 index=np.zeros(104,int);loops=np.zeros(104,int); data=[];log=[]
 for i,p in enumerate(roots):
    quality,a,root=max(sources,key=lambda e:e[0]*np.exp(-.23*abs(e[2]-p)) if abs(e[2]-p)<=5 else 0)
    assert abs(root-p)<=5
    start=round(rate*(a*.05-.047))
    # Filter the actual waveform with soft harmonic masks, retaining its phase and envelope.
    buf=np.pad(x,(4096,16384))[start+4096-1500:start+4096-1500+16384]
    f=np.fft.rfftfreq(len(buf),1/rate)
    spec0=abs(np.fft.rfft(buf[1500:5250]*np.hanning(3750),len(buf)))
    near=np.flatnonzero(abs(f-hz(root))<max(2,hz(root)*.024))
    tune=f[near[spec0[near].argmax()]]
    weight=np.zeros(len(f))
    for j in range(1,limit+1):
        width=min(tune*.20,max(7,tune*j*.011))
        weight+=np.exp(-.5*((f-j*tune)/width)**2)*(1 if j==1 else .72/j**.16)
    weight[f*hz(p)/tune>5600]=0
    filtered=np.fft.irfft(np.fft.rfft(buf)*weight)[1500:]
    wave=resample_poly(filtered,1000,round(1000*hz(p)/tune))[:3750]
    loop=round(round(.13*hz(p))*rate/hz(p))
    fade=np.linspace(0,1,750)
    wave[-750:]=wave[-750:]*(1-fade)+wave[-750-loop:-loop]*fade
    wave*=np.linspace(1,.72 if role=='Synth' else .52,3750)
    wave[:65]*=np.linspace(0,1,65)
    wave=np.tanh(wave/(np.std(wave)*2.4))
    wave=np.rint(120*wave).astype('i1')
    index[p]=i+1;loops[p]=loop
    data.append(wave);log.append(dict(note=p,source_midi=root,stem_seconds=start/rate,loop_samples=loop))
 manifest[role]=log
 np.stack(data).tofile(B/bank)
 header.append('#define '+bank.upper()+'_BYTES '+str(len(data)*3750)+'U')
 for name,arr in [(bank,index),(bank+'loop',loops)]:
    header.append('static unsigned '+name+'[]={'+','.join(map(str,arr))+'};')
 for a,z,p in notes:
    v=midi[a,p]
    g=round({'Synth':8,'Keyboard':4,'Bass':5}[role]+v*{'Synth':.062,'Keyboard':.032,'Bass':.035}[role])
    gain[a:z]|=min(15,g)<<shift
    idx=np.arange((z-a)*625)
    loop=loops[p]
    idx[idx>=3750]=3750-loop+(idx[idx>=3750]-3750)%loop
    y=data[index[p]-1][idx].astype(float)*min(15,g)*8
    y[-96:]=np.trunc(y[-96:]/96)*np.arange(95,-1,-1)
    reference[625*a:625*z]+=y
 print(role,len(roots),[(e['note'],e['source_midi']) for e in log])
assert max(abs(reference))<32767
reference.astype('<i2').tofile(B/'reference.pcm')
gain.tofile(B/'gain')
(B/'synth.h').write_text('\n'.join(header)+'\n')
(B/'samples.json').write_text(json.dumps(manifest,indent=2))
