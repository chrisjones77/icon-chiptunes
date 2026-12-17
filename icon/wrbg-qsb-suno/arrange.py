"""Select Suno MIDI pitches using the accompanying stem and film spectra."""
from pathlib import Path
import json,sys,subprocess,hashlib
import numpy as np
import mido
from scipy.signal import correlate

b=Path('build')
n=4329
master=Path(sys.argv[1])
assert hashlib.sha256(master.read_bytes()).hexdigest()=='a9261d6431ba305fc1e50934fc6c109ec51d530cf0a89a204c9edfcbc97384e1'
def decode(path,rate=8000):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',path,'-ac','1','-ar',str(rate),'-f','f32le','-']),'<f4')
def events(name):
    t=0
    live={}
    for msg in mido.MidiFile('assets/'+name+'.mid'):
        t+=msg.time
        if msg.type not in ('note_on','note_off'):continue
        if msg.note in live:
            start,v=live.pop(msg.note)
            yield start,t,msg.note,v
        if msg.type=='note_on' and msg.velocity:live[msg.note]=(t,msg.velocity)
def spec(x):
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,(120,1600)),640)[::400][:n]
    idx=np.rint(440*2**((np.arange(104)-69)/12)*2048/8000).astype(int)
    return abs(np.fft.rfft(frames*np.hanning(640),2048))[:,idx]
ref=decode(master)
mix=spec(ref)
names=['Synth','Keyboard','Bass','Guitar','Vocals','Woodwinds','FX']
stems={name:decode('assets/'+name+'.mp3') for name in names+['Drums','Percussion']}
summed=sum(stems.values())
cross=correlate(ref,summed,mode='full',method='fft')
lag=int(cross.argmax())-len(summed)+1
print('audio offset samples',lag, 'correlation',float(cross.max()/np.linalg.norm(ref)/np.linalg.norm(summed)))
def lane(name,delay):
    table=np.zeros((n,104))
    for start,end,p,v in events(name):
        if 20<=p<104:
            i=max(0,round((start+delay)*20))
            j=min(n,max(i+1,round((end+delay)*20)))
            table[i:j,p]=v
    return table
weight=np.zeros_like(mix)
fits=[]
for name in names:
    spectrum=spec(stems[name])
    raw=lane(name,0)
    i,p=np.where(raw[:,52:]>0);p+=52
    values=[np.mean(spectrum[np.clip(i+k,0,n-1),p]) for k in range(-12,13)]
    fits.append(values)
    print(name,np.argmax(values)-12,round(max(values)/np.mean(values),2))
delay=(np.sum(fits,axis=0).argmax()-12)/20+lag/8000
print('delay',delay)
# Refine the common onset against pitched, time-varying energy in the film.
candidates=np.arange(delay-.075,delay+.076,.005)
points=[]
for name in ('Synth','Keyboard','Vocals','Guitar'):
    for start,end,p,v in events(name):
        if 55<=p<96 and end-start>.045:
            points.append((start,p,v))
start,pitch,velocity=np.array(points).T
def match(d):
    t=np.clip(np.rint((start+d)*20).astype(int),1,n-2)
    p=pitch.astype(int)
    return np.average(mix[t,p]-.5*mix[t-1,p]+.25*mix[t+1,p],weights=velocity)
delay=float(candidates[np.argmax([match(d) for d in candidates])])
print('refined',delay)
parts={}
for name in names:
    table=lane(name,delay)
    spectrum=spec(np.pad(stems[name],(max(0,lag),0))[max(0,-lag):])
    parts[name]=np.sqrt(table)*(spectrum+.1)**.55*(mix+.1)**.45
for dest,lo,hi,owners in [('score',65,104,['Synth','Keyboard','Guitar','Vocals','FX','Woodwinds']),
                           ('harmony',53,65,['Synth','Keyboard','Guitar','Vocals','Woodwinds']),
                           ('bass',20,53,['Bass'])]:
    strength=np.maximum.reduce([parts[o][:,lo:hi] for o in owners])
    line=np.zeros(n,'u1')
    for k,row in enumerate(strength):
        if k and line[k-1]:row[int(line[k-1])-lo]*=1.12
        if row.max()>1.5:line[k]=lo+row.argmax()
    print(dest,np.count_nonzero(line))
    line.tofile(b/dest)
# Cluster 50 ms drum attacks by spectrum, retaining a real strike for each cluster.
from scipy.cluster.vq import kmeans2
drums=decode('assets/Drums.mp3',12500)+.75*decode('assets/Percussion.mp3',12500)
hits=set()
for name in ('Drums','Percussion'):
    for t,_,p,v in events(name):
        k=round((t+delay)*20)
        if 0<=k<n:hits.add(k)
hits=np.array(sorted(hits))
pos=hits*625-round(lag*12500/8000)
samples=np.pad(drums,(625,1250))[pos[:,None]+625+np.arange(625)]
samples*=np.minimum(1,np.minimum(np.arange(625)/12,np.arange(624,-1,-1)/50))
energy=np.std(samples,axis=1)
valid=energy>.015
samples=samples[valid];hits=hits[valid]
features=np.log1p(abs(np.fft.rfft(samples,640))[:,:320].reshape(-1,32,10).mean(axis=2))
centers,labels=kmeans2(features,31,iter=25,minit='++',seed=7)
kit=np.zeros((32,625),'<i2')
rhythm=np.zeros(n,'u1')
for j,c in enumerate(centers):
    subset=np.flatnonzero(labels==j)
    if len(subset):
        closest=subset[np.argmin(np.linalg.norm(features[subset]-c,axis=1))]
        kit[j+1]=np.clip(samples[closest]*8500,-7000,7000)
        rhythm[hits[subset]]=j+1
(b/'kit').write_bytes(kit.tobytes()+rhythm.tobytes())
print('drum triggers',len(hits))
(b/'alignment.json').write_text(json.dumps(dict(audio_delay=lag/8000,midi_to_film_seconds=delay,drum_triggers=len(hits)),indent=2))
