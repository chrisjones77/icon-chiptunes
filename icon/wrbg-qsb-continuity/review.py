"""Audit score preservation and compare the two actual solo recordings with Suno."""
import json,base64,re,subprocess as sp,mido,numpy as np
from scipy.io.wavfile import write
from pathlib import Path
r=22050
out=Path('dist')
prior=Path('../wrbg-qsb-phrases')
def load(p):return json.loads(p.read_text())
old=load(prior/'build/parts.json')['Synth']
new=load(Path('build/parts.json'))['Synth']
added=load(Path('build/recovered.json'))
assert sorted(old+added)==new
assert Path('build/bass').read_bytes()==(prior/'build/bass').read_bytes()
time=.327
notes=[]
for m in mido.MidiFile('assets/Synth.mid'):
 time+=m.time
 if m.type=='note_on' and m.velocity and 60<=m.note<=88:
  i=round(time*20);notes.append([i,i+1,m.note])
events={(a,p) for a,b,p in notes}
assert all((a,p) in events for a,b,p in new)
t=np.arange(round(216.432*r))/r
def align(x,pos):return np.interp(pos*r,np.arange(len(x)),x,left=0,right=0)
def solo(root,n):
 b=root/'solo/build'
 info=load(b/'verification.json')
 assert f'notes={n} underruns=0' in info['guest'] and 'joined=1 faults=0' in info['guest']
 assert (b/'score').read_bytes()==(root/'build/score').read_bytes()
 assert all((b/name).read_bytes()==bytes(4329) for name in ('bass','harmony'))
 return align(np.fromfile(b/'speaker.f32','<f4'),t*info['clock_scale']+info['onset_offset'])
def match(x):
 log=sp.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(r),'-ac','1','-i','-','-af','ebur128','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True).stderr.decode()
 L=float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1]);print('LUFS',L)
 return x*10**((-20-L)/20)
source=align(np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i','assets/Synth.mp3','-vn','-ac','1','-ar',str(r),'-f','f32le','-']),'<f4'),t-.047)
before=solo(prior,len(old))
after=solo(Path('.'),len(new))
for start,end in [(523,559),(611,661),(895,938)]:
 sl=slice(round((start*.05+.015)*r),round((end*.05-.015)*r))
 print(start/20,end/20,'attacks',sum(start<=a<end for a,b,p in added),'RMS before/after',np.std(before[sl]),np.std(after[sl]))
 assert np.std(before[sl])<.001 and np.std(after[sl])>.005
def actual(a,b,p):
 seg=after[round((a*.05+.012)*r):round((b*.05-.012)*r)]
 mag=abs(np.fft.rfft(seg*np.hanning(len(seg)),32768))
 hz=(np.argmax(mag[300:5000])+300)*r/32768
 return 1200*np.log2(hz/(440*2**((p-69)/12)))
errors=np.array([actual(*n) for n in added])
print('added pitches within 20 cents',np.sum(abs(errors)<20),'of',len(errors),'max cents',max(abs(errors)))
assert max(abs(errors))<20
takes=np.stack([match(x) for x in (source,before,after)])
pcm=np.rint(takes*29000/abs(takes).max()).astype('<i2')
lanes=[notes,old,[[a,b,p,[a,b,p] in added] for a,b,p in new]]
(out/'Compare.html').write_text(Path('player.template').read_text().replace('NOTEDATA',json.dumps(lanes)).replace('WAVEDATA',base64.b64encode(pcm.tobytes()).decode()))
write(out/'Lead.wav',r,pcm[2])
clips=[]
for a in (26,39):
 for x in pcm[:,a*r:(a+8)*r]:
  y=x.astype(float);y[:220]*=np.linspace(0,1,220);y[-220:]*=np.linspace(1,0,220)
  clips.extend([y,np.zeros(r//2)])
write(out/'Synth-Old-New.wav',r,np.concatenate(clips).astype('<i2'))
