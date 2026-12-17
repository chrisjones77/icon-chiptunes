"""Prepare a time-corrected, equal integrated loudness A/B/C and audit exact note onsets."""
from pathlib import Path
import numpy as np,subprocess as sp,json,base64,re,mido
from scipy.io.wavfile import write
r=22050
out=Path('dist')
def read(p):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',p,'-vn','-ac','1','-ar',str(r),'-f','f32le','-']),'<f4')
orig=read(Path.home()/'Downloads/Media/Audio/Quantize Something Blue (Chiptune Instrumental Remix).mp3')
assert abs(len(orig)/r-216.432)<.001
def match(x):
    log=sp.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(r),'-ac','1','-i','-','-af','ebur128','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True).stderr.decode()
    L=float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1]);print('LUFS',L)
    return x*10**((-20-L)/20)
time=.327
events=set()
for m in mido.MidiFile('assets/Synth.mid'):
    time+=m.time
    if m.type=='note_on' and m.velocity:events.add((round(time*20),m.note))
lanes=[[[int(i),int(i+1),p] for i,p in sorted(events) if 60<=p<=88]]
def capture(folder,name):
    info=json.loads((folder/'build/verification.json').read_text())
    take=read(folder/f'dist/QSB-{name}.mp4')
    x=np.interp(np.arange(len(orig))*info['clock_scale']+info['onset_offset']*r,np.arange(len(take)),take)
    data=np.fromfile(folder/'build/score','u1')
    hits=np.flatnonzero((data!=0)&(data!=np.r_[0,data[:-1]]))
    edges=np.r_[np.flatnonzero(data!=np.r_[0,data[:-1]]),len(data)]
    lanes.append([[int(i),int(j),int(data[i]&127)] for i,j in zip(edges,edges[1:]) if data[i]])
    matched=sum((int(i),int(data[i]&127)) in events for i in hits)
    print(name,len(hits),'exact tick and pitch',matched,'E-flat4 attacks',[i/20 for i in hits if 810<=i<838 and data[i]&127==63])
    if name=='Phrases':assert matched==len(hits)==len(json.loads(Path('build/parts.json').read_text())['Synth'])
    # Check recorded strength at E-flat4 before/after each source reattack.
    def strength(t):
        a=round(t*r); y=x[a:a+round(.035*r)]
        return abs(np.mean(y*np.exp(2j*np.pi*311.127*np.arange(len(y))/r)))
    print('E-flat4 attack vs preceding 35ms, dB', [round(float(20*np.log10(strength(i/20+.005)/strength(i/20-.04))),1) for i in (812,820,823,830,835)])
    return match(x)
takes=np.stack([match(orig),capture(Path('../wrbg-qsb-trio'),'Trio'),capture(Path('.'),'Phrases')])
pcm=np.rint(takes*29000/abs(takes).max()).astype('<i2')
(out/'Compare.html').write_text(Path('player.template').read_text().replace('NOTEDATA',json.dumps(lanes)).replace('WAVEDATA',base64.b64encode(pcm.tobytes()).decode()))
clips=[]
for a in (39,169):
    for x in pcm[:,a*r:(a+8)*r]:
        y=x.astype(float);y[:220]*=np.linspace(0,1,220);y[-220:]*=np.linspace(1,0,220)
        clips.extend([y,np.zeros(r//2)])
write(out/'Suno-First-Phrases.wav',r,np.concatenate(clips).astype('<i2'))
