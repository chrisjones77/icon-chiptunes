from pathlib import Path
import numpy as np, subprocess as sp,json
from scipy.signal import correlate,correlation_lags
from scipy.io.wavfile import write
r=22050
def read(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',p,'-vn','-ac','1','-ar',str(r),'-f','f32le','-']),'<f4')
media=Path.home()/'Downloads/Media'
orig=read(media/'Audio/Quantize Something Blue (Chiptune Instrumental Remix).mp3')
film=read(media/'Video/QSB-Chiptune-Cut.mp4')
guest=read('dist/QSB-Trio.mp4')
info=json.load(open('build/verification.json'))
def lag(a,b):
 x=correlate(a,b); i=x.argmax()
 return (i-len(b)+1)/r,x[i]/(np.linalg.norm(a)*np.linalg.norm(b))
delay,corr=lag(film,orig)
print(len(orig)/r,len(film)/r,delay,corr)
score=np.fromfile('build/score','u1').astype(int)
t=np.arange(len(orig))/r
def align(x,off,scale=1):return np.interp((t*scale+off)*r,np.arange(len(x)),x,left=0,right=0)
icon=align(guest,info['onset_offset']+delay*info['clock_scale'],info['clock_scale'])
sy=align(read('assets/Synth.mp3'),delay-.047)
def measure(x):
 centers=np.rint((np.arange(len(score))*.05+.025-delay)*r).astype(int)
 frames=np.pad(x,30000)[centers[:,None]+30000+np.arange(-700,700)]
 freq=np.fft.rfftfreq(8192,1/r)
 s=abs(np.fft.rfft(frames*np.hanning(1400),8192))[:,95:1190]
 p=np.rint(69+12*np.log2(freq[95:1190][s.argmax(1)]/440)).astype(int)
 return p,s.max(1)
for x in [orig,sy,icon]:
 p,v=measure(x)
 keep=(v>np.percentile(v,95)*.12)
 for a,b in [(0,216),(39,47),(169,177)]:
  mask=keep & (np.arange(len(p))>=20*a)&(np.arange(len(p))<20*b)
  d=(score-p)[mask]
  print(a,mask.sum(),np.round([np.mean(d==0),np.mean(d%12==0),np.mean(score[mask]==0)],3))
 print('offset',max((round(np.mean(np.roll(score,k)[keep]==p[keep]),4),k) for k in range(-12,13)))
print('jumps',np.sum((abs(np.diff(score))>=12)&(score[1:]>0)&(score[:-1]>0)), 'short', np.sum(np.diff(np.r_[0,np.flatnonzero(np.diff(score))+1,len(score)])[score[np.r_[0,np.flatnonzero(np.diff(score))+1]]>0]==2))
p,v=measure(sy)
for a in [39,169]:
 print('synth',p[a*20:a*20+40]);print('score',score[a*20:a*20+40])
print('common',sorted(zip(*np.unique((score-p)[(score>0)],return_counts=True)),key=lambda x:-x[1])[:8])
import mido,re,base64
time=.327
events=[]
for m in mido.MidiFile('assets/Synth.mid'):
 time+=m.time
 if m.type=='note_on' and m.velocity and 60<=m.note<104:
  i=round(time*20)
  if i<len(score): events.append((time,m.note,score[i],score[i-1]))
for a,b in [(0,217),(39,47),(169,177)]:
 e=[(n,x,y) for t0,n,x,y in events if a<=t0<b]
 print('midi',a,len(e),sum(n==x for n,x,y in e),sum(n==x==y for n,x,y in e))
print([e[:2] for e in events if 39<=e[0]<41])
out=Path('dist/review')
def match(x):
 log=sp.run(['ffmpeg','-hide_banner','-f','f32le','-ar',str(r),'-ac','1','-i','-','-af','ebur128','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True).stderr.decode()
 L=float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1]);print('LUFS',L)
 return x*10**((-20-L)/20)
pair=np.stack([match(orig),match(icon)],axis=1)
pair*=.89/abs(pair).max()
def save(name,x):write(out/name,r,np.rint(32767*x).astype('<i2'))
save('Suno-left-ICON-right.wav',pair)
clips=[]
for a in (39,169):
 for x in pair[a*r:(a+8)*r].T:
  y=x.copy();y[:220]*=np.linspace(0,1,220);y[-220:]*=np.linspace(1,0,220)
  clips.extend([y,np.zeros(r//2)])
save('Suno-then-ICON.wav',np.concatenate(clips))
(out/'Compare.html').write_text(Path('player.template').read_text().replace('WAVEDATA',base64.b64encode((out/'Suno-left-ICON-right.wav').read_bytes()).decode()))
