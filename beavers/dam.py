"""Bionic Beaver Blistering Bluegrass Beats • original score and stereo synth."""
import sys,math
sys.path.insert(0,'modules')
import mido as md,numpy as np,soundfile as sf,scipy.signal as sig
from scipy.ndimage import uniform_filter1d
rng=np.random.default_rng(19871226)
title='Bionic Beaver Blistering Bluegrass Beats (Dam Overdrive)'
R=44100
# Each bar has sixteen steps. The last lap climbs a whole step.
A='G G C G E C D D G B C G A D G D'
B='E E C G A C D B E D C G A D G G'
parts=[('Ignition','G G C D',180),('Tail slap',A,180),('Copper wire',B,180),('Trading fours',A,180),('Stump dance','E E C C G G D B E C D D',180),('Overdrive',B,194),('Up the creek',A,208),('Home','G C D G G',216)]
bars=[];starts=[0.0]
for j,(desc,prog,bpm) in enumerate(parts):
 for n,ch in enumerate(prog.split()):
  b=len(bars)
  bpm=next(v for k,v in reversed([(0,192),(12,204),(20,188),(28,212),(36,196),(44,220),(52,208),(56,104),(60,208),(64,214),(72,222),(80,228),(88,236),(95,118),(96,240)]) if b>=k)
  bars.append((j,n,ch,bpm));starts.append(starts[-1]+240/bpm)
dur=starts[-1]+1.1
channels=[np.zeros(round(R*dur),'f') for _ in range(11)]
events=[[] for _ in channels]
names=['Five string','Pulse','Fiddle','Upright','Mandolin','Kit','Teeth','Pond slap','Pip','Gnawbert','Big Chisel']
programs=[105,80,110,32,25,0,0,0,85,85,85]
C={'G':(43,55,59,62,67,71,74),'C':(36,55,60,64,67,72,76),'D':(38,57,62,66,69,74,78),'E':(40,55,59,64,67,71,76),'B':(35,54,59,63,66,71,75),'A':(33,57,60,64,69,72,76)}
# G runs, blue third, little sixteenth pickups. Periods tie, dashes rest.
hook=[
'67 . 70 71 74 . 71 67 - 69 71 . 67 . 62 64',
'67 71 74 76 74 . 71 . 69 67 64 62 59 . 62 .',
'64 . 67 69 72 . 76 . - 74 72 69 67 . 64 .',
'62 64 67 . 71 . 74 71 67 . . . - 62 64 66',
'67 . 71 74 76 . . 74 71 . 67 . 64 67 71 .',
'72 . 76 79 76 . 72 . 69 67 64 . 60 . 64 .',
'66 69 72 . 71 69 66 62 69 . 71 72 74 . 76 .',
'78 . . . 74 . 69 . - - 62 64 65 66 69 66',
'67 . 70 71 74 . 71 67 - 69 71 . 74 . 76 .',
'78 75 71 . 66 . 63 . 66 71 75 . 78 . 75 .',
'76 . 79 81 79 . 76 72 74 72 69 . 67 . 64 .',
'62 67 71 . 74 . 71 . 67 . . 66 64 . 62 .',
'60 . 64 67 69 . 72 . 76 72 69 . 64 . 67 .',
'66 69 72 74 78 . 74 72 69 . 66 . 62 64 65 66',
'67 . 71 . 74 71 67 62 59 . 62 . 67 . . .',
'- 62 64 66 69 . 74 . - - 69 72 71 69 66 62']
high=[
'76 . . 74 71 67 64 . 67 . 71 . 74 . 76 .',
'79 . 78 76 74 . 71 . 76 . . . - 67 69 71',
'72 . 67 64 60 . 64 . 69 67 64 67 72 . 76 .',
'74 . . . 71 67 62 . 67 . 69 71 74 . 71 .',
'69 . . 67 64 . 60 . 64 69 72 76 81 . 79 .',
'76 . 72 . 67 69 72 . 76 . 74 72 69 . 67 .',
'66 . 69 74 78 . 76 . 74 72 69 . 66 . 62 .',
'63 . 66 . 71 . . . 75 . 78 . 81 78 75 71',
'79 . . . 76 . 74 71 67 . 71 76 79 . 76 .',
'78 . 74 69 66 . 69 . 74 . 78 . 81 . 78 .',
'79 . 76 72 69 . 67 . 64 . 67 72 76 . 72 .',
'71 . . . 74 71 69 67 62 . 64 . 67 . 71 .',
'72 69 64 . 60 . 64 . 67 69 72 . 76 . 72 .',
'69 . 66 62 69 . 72 . 74 . 78 . 76 74 72 69',
'71 . 67 62 59 62 67 71 74 . . 71 69 67 64 62',
'67 . . . - - 67 69 71 . 74 . 79 . . .']
def tone(j,k,d):
 x=np.arange(round(R*d))/R
 f=440*2**((k-69)/12); tau=2*np.pi
 p=f*x; noise=rng.standard_normal(len(x))
 if j==7:
  # Paddle tail, cedar knock and delayed splash
  y=.92*np.sin(tau*(81*x+1.9*(1-np.exp(-120*x))))*np.exp(-21*x)
  y+=.54*np.sin(tau*317*x)*np.exp(-64*x)+noise*(.49*np.exp(-93*x)+.18*np.exp(-19*x)*(x>.017))
  y+=.24*np.sin(tau*(470*x+2500*x*x))*np.exp(-30*x)
 elif j>=8:
  # Three sizes of wordless woodland chirp, with a rapidly closing vowel.
  q=x/d
  pitch=f*(.68+.42*(1-np.exp(-31*q))-.22*q**3+.035*np.sin(37*q))
  if k%2:pitch*=.94+.31*q
  phase=tau*np.cumsum(pitch)/R
  form=[1390,1030,720][j-8]*(1+.28*np.sin(q*4.5))
  y=sum(np.sin(phase*h)*(.47/h+.46*np.exp(-((h*pitch-form)/380)**2)+.13*np.exp(-((h*pitch-2550)/480)**2)) for h in range(1,11))
  y*=np.sin(math.pi*q)**.56*(.83+.17*np.sin(x*116))
 elif j==0:
  p+=.045*(1-np.exp(-95*x))
  y=sum(g*np.sin(tau*p*h*(1+.00008*h*h))*np.exp(-(6+3*h)*x) for h,g in enumerate([0,1,.54,.57,.25,.21,.15,.08]))
  y+=.16*noise*np.exp(-185*x)+.19*np.sin(tau*687*x)*np.exp(-51*x)
 elif j==1:
  p+=.03*np.sin(tau*6*x)
  y=(.7*sig.square(tau*p,.32+.09*np.sin(24*x))+.4*sig.sawtooth(tau*p*.997,.5))*np.exp(-3.3*x)
 elif j==2:
  p=p-.23*(1-np.exp(-x*40))+.13*np.sin(tau*5.6*x)*np.minimum(1,x*5)
  y=sum(g*np.sin(tau*h*p) for h,g in enumerate([0,.85,.42,.32,.24,.11,.19,.09]))*np.minimum(1,x*58)*np.exp(-1.7*x)+.018*noise
 elif j==3:
  y=(np.sin(tau*p)+.48*np.sin(tau*2*p)*np.exp(-4*x)+.2*np.sin(tau*3*p)*np.exp(-10*x))*np.exp(-2.9*x)
 elif j==4:
  y=(.72*sig.sawtooth(tau*p,.52)+.52*sig.sawtooth(tau*p*1.009,.44)+.24*noise)*np.exp(-24*x)
 elif k==36:y=np.sin(tau*(51*x+1.47*(1-np.exp(-87*x))))*np.exp(-17*x)
 elif k==38:y=(.66*noise+.55*np.sin(tau*191*x))*np.exp(-25*x)
 elif k==42:y=np.diff(noise,prepend=0)*np.exp(-67*x)
 else:y=(np.sin(tau*827*x)+.6*np.sin(tau*412*x)+.43*noise)*np.exp(-56*x)
 return y*np.minimum(x*(230 if j==3 else 1400),1)*np.clip((d-x)*110,0,1)
def play(j,s,k,len16,vol,delay=0):
 if j<5 or j>=8:k+=trans
 dt=s*step+delay+(s%2)*.003+rng.uniform(-.0018,.0018)
 u=round((starts[b]+dt+.015)*R)
 d=len16*step
 vol*=rng.uniform(.94,1.04)
 y=tone(j,k,d)*vol
 channels[j][u:u+len(y)]+=y
 tick=max(0,round((b*16+dt/step)*120))
 events[j].append((tick,k,round(120*min(len16,2.4 if j==0 else 16)),int(np.clip(vol*[770,950,900,510,1090,485,850,480,850,850,850][j],23,122))))
def line(seq,j,vol,octave=0):
 a=seq.split();assert len(a)==16
 for s,k in enumerate(a):
  if k in '.-':continue
  n=1
  while s+n<16 and a[s+n]=='.':n+=1
  play(j,s,int(k)+octave,max(n-.1,3.7 if j==0 else .9),vol*(1 if s%4==0 else .83 if s%2==0 else .69))
for b,(sec,i,key,bpm) in enumerate(bars):
 step=15/bpm;trans=2 if sec>=6 else 0;ch=C[key];root=ch[0]
 if sec==7 and i==4:
  play(8,0,79,2,.107);play(9,2,74,2,.11);play(10,5,55,4,.11)
  play(7,9,39,5,.22)
  break
 def chatter(start,count):
  for z in range(count):play(6,start+z*.48,76,1.1,.071 if z%2==0 else .044)
 def call(w,s,n,h=2,g=.09):play(8+w,s,ch[n]+[12,0,-12][w],h,g)
 def burst(s,j):
  for z,n in enumerate([1,2,3,4,5,6,4,3,5,4,3,2]):
   play(j,s+z*2/3,ch[n]+(12 if j==2 and n<4 else 0),2.85 if j==0 else .63,(.118 if j==0 else .11)*[1,.68,.75][z%3])
 # Frequent short calls in the gaps of the lead.
 if b in [1,5,9,13,17,23,27,37,41,65,69,81,85]:
  for r in range(3):call(r,8+r*2,4-r,1.65,.10)
 if 12<=b<16 or 28<=b<32 or 44<=b<52 or 72<=b<76 or 88<=b<92:
  # Split bar into 3+3+2, then contract it to 3+2+3.
  accents=[0,3,6,8,11,14] if b%2==0 else [0,3,5,8,11,13]
  for z,u in enumerate(accents):
   play(3,u,root+(7 if z%2 else 0),2.48,.17)
   play(5,u,38 if z in (1,4) else 36,2,.138)
   if z in (0,3):play(7,u,39,3,.195)
   if z%2:play(4,u+.4,ch[4],2,.098)
  if b in (15,31,47,75,91):
   for z in range(8):play(1,z,ch[[6,5,4,3,4,3,2,1][z]],.88,.126)
   for r in range(3):call(r,8+r*1.5,4-r,1.45,.14)
   chatter(12,6)
  elif b>=44 and b<52:
   # A three-way hocket, followed by the answering side of the pond.
   for z in range(24):
    j=[0,2,1][(z//3+b)%3];u=z*2/3
    k=ch[[1,3,2,4,6,5,4,3,5,4,2,3][(z+b)%12]]
    play(j,u,k+(12 if j==1 and k<70 else 0),2.3 if j==0 else .65,[.124,.128,.139][j])
   call(b%3,5,4,2,.106);call((b+1)%3,13,5,1.6,.097)
  else:
   burst(0,0 if b%2 else 2);burst(8,1 if b%2 else 0)
   chatter(6,4);call(b%3,12,4)
  continue
 if 56<=b<60:
  # The dam breaks. Four slow bars of pitching bass, hiccups and answers.
  for z,u in enumerate([0,1.5,5,7,10.5,14]):
   if b==59 and u>7:break
   play(3,u,root-12 if z==0 and root>=38 else root,1.48,.205)
   play(7,u,39,2,.204)
   play(1,u,ch[[1,2,3,5,4,1][z]]-12,1.24,.098)
  for u in [4,12]:play(5,u,38,2,.156)
  for r in range(3):call((b+r)%3,2+r*3,3+r,2.3,.127)
  if b==59:
   for z in range(16):play(0,8+z*.5,ch[[1,3,2,4,3,5,4,6][z%8]],1.64,.06+.005*z)
  else:chatter(11,9)
  continue
 if b==95:
  # Fake ending and a single small protest from Pip.
  for j in [0,2,3,4,5,7]:play(j,0,{0:67,2:71,3:43,4:74,5:36,7:39}[j],3,.14)
  call(0,9,4,1.3,.13);call(0,10.6,5,2,.14)
  continue
 if b>=92 and b<=94:
  for z in range(8):play(6,z*2+1,76,1,.05)
  for r in range(3):call(r,4*r,4,2,.09)
 if sec==0:
  if i==0:call(0,7,4);call(1,9,4);play(7,12,39,4,.21)
  if i==1:chatter(6,6);call(2,8,4,2.5,.115)
 if sec==4:
  # Stop-time lodge stomp. Rotate the caller, then let the whole dam answer.
  for s0 in ([0,6,11] if i%2==0 else [0,7,10,14]):
   play(7,s0,39,3.6,.204);play(3,s0,root,2.7,.143)
  chatter(3,5);chatter(12,4)
  j=i%3
  call(j,0,3,2.3,.13);call(j,3,4,1.65,.112)
  call((j+1)%3,6,5,2.6,.103);call((j+2)%3,9,4,2.3,.119)
  if i>3:
   for h in [0,1,2]:call(h,11,4-h,2.7,.08)
  if 4<=i<=9:burst(0,0 if i%2==0 else 2)
  if i>=10:
   for z in range(16):play(5,z,38,1.5,.025+.005*z)
   for z in range(8):play(0,2*z,ch[1+z%6],3,.092)
  continue
 if sec in (1,2,3,5,6):
  if i%4 in (0,2):play(7,0,39,4,.152)
  if i%4==1:chatter(10,5)
  if i%4==3:
   call(0,8,3);call(1,10,4);call(2,12,4,2.6,.117);play(7,14,39,4,.185)
  if sec==6 and i%4==2:
   for h in range(3):call(h,6+h*2,4-h,2.2,.07)
 if sec==7:play(7,0,39,4,.185)

 if sec==7 and i==3:
  for s in [0,6,10]:
   play(3,s,43,4,.19);play(5,s,36,3,.19)
   for n in [59,62,67]:play(4,s,n,2,.074)
   play(1,s,79 if s==0 else 74 if s==6 else 67,2,.125)
  for h,k in enumerate([55,59,62,67,71,74,79]):play(0,10+h*.45,k,7,.13)
  play(2,10,79,11,.085);play(3,12,31,10,.15);continue
 if sec==0 and i<2:
  line(hook[i],0,.14)
  for s in [0,4,8,12]:play(6,s,76,1,.08)
  if i==1:
   for s in [10,12,14,15]:play(5,s,38,2,.046+.008*(s-10))
  continue
 sparse=sec==4 or (sec==3 and i in (3,7,11,15))
 for q in range(4):
  s=q*4
  if sparse and q==3:continue
  note=root if q%2==0 else root+(7 if root<40 else -5)
  if q==3 and i%4==3 and b+1<len(bars):note=C[bars[b+1][2]][0]-1
  play(3,s,note,3.55,.17 if q%2==0 else .135)
  play(5,s,36 if q%2==0 else 38,3,.17 if q%2==0 else .105)
  if not sparse:
   play(5,s+2,42,1.5,.036)
   for k in ch[1:4]:play(4,s+2,k,2,.057,.004)
  if sec in [5,6] and q%2:play(6,s+3,76,1,.037)
 if i%4==3 and not sparse:
  for s in [13,14,15]:play(5,s,38,1.8,.044+.011*(s-13))
 if sec in [3,5,6] and i in ([2,3,6,7,10,11,14,15] if sec==3 else [3,7,11,15]):
  first=0 if i%4==2 or sec==6 else 2
  burst(0,first);burst(8,2-first)
  continue
 if sec in [1,3,6]:
  j=0 if sec==1 else ([0,1,2,0][i//4] if sec==3 else (1 if i<8 else 0))
  line(hook[i],j,[.137,.119,.108][j])
  if sec==6 and i>=8:line(hook[i],1,.056)
  if sec==1 and i in (2,4,8,10,14):
   play(2,0,ch[4],6,.059);play(2,8,ch[3],6,.047)
 elif sec in [2,5]:
  j=2 if sec==2 or i<8 else 1
  line(high[i],j,.117)
  if sec==5 and i>7:
   for s,k in [(0,ch[2]),(8,ch[3])]:play(2,s,k,7,.067)
 elif sec==7:
  j=0;line(hook[[0,2,13][i]],0,.139)
 else:
  j=1;line(hook[[2,7][i-2]],1,.115)
 if j!=0:
  for s,n in enumerate([1,3,2,4,3,2,4,2,1,4,3,2,5,3,2,4]):
   if sparse and s%2:continue
   play(0,s,67 if s in [3,6,9] else ch[n],3.9,.066*(1 if s%4==0 else .75))
 elif sec==3 and i%4==3:
  for s,n in enumerate([3,4,5,6]):play(1,s+12,ch[n],1,.085)
 if sec==5 and i==15:
  for s,k in enumerate([67,69,71,73]):play(1,12+s,k,1,.075)
# Chip quantization only on the pulse channel. Keep the steel-string attack wide.
mix=np.zeros((len(channels[0]),2),'f')
for j,x in enumerate(channels):
 if j==1:x=sig.resample_poly(np.round(sig.resample_poly(x,1,4)*384)/384,4,1)[:len(x)]
 x=sig.sosfilt(sig.butter(2,[72,90,100,35,200,35,320,42,230,200,120][j],'highpass',fs=R,output='sos'),x)
 x=sig.sosfilt(sig.butter(2,[9500,4700,7100,1650,9000,9100,7600,8200,6200,5900,4800][j],fs=R,output='sos'),x)
 pan=[-.24,.29,.14,0,.47,0,-.44,.10,-.65,.64,0][j]
 for c in range(2):
  mix[:,c]+=x*np.sqrt(1+(2*c-1)*pan)
  if j not in (3,5):
   for t,g in [(.033,.12),(.074,.09),(.114,.064),(.214,.046),(.334,.031)]:
    u=round((t+.009*c)*R);mix[u:,c]+=g*x[:-u]
rms=np.sqrt(np.maximum(0,uniform_filter1d(np.mean(mix**2,axis=1),round(.14*R))))
# Cartoon spring dives, panned by the three kits. Audio-only production effects.
for bar,s0,n,f0,f1 in [(3,11,5,320,1520),(19,12,4,1230,310),(35,9,7,340,1400),(51,12,4,1750,320),(55,8,8,1450,80),(59,8,8,114,1550),(79,11,5,350,1860),(95,0,4,880,69),(100,9,5,320,56)]:
 step=15/bars[bar][3];u=round(R*(starts[bar]+s0*step+.015));x=np.linspace(0,1,round(n*R*step))
 ph=np.cumsum(f0*(f1/f0)**x*(1+.045*np.sin(x*40)))*2*np.pi/R
 sound=(np.sin(ph)+.22*sig.square(ph))*np.sqrt(np.sin(x*np.pi))*.081
 mix[u:u+len(x)]+=sound[:,None]*np.stack([np.sqrt(2*x),np.sqrt(2-2*x)],1)
mix*=np.minimum(1,(.135/np.maximum(.001,rms))**.47)[:,None]
mix=np.tanh(mix*1.64)*.93
with sf.SoundFile('Dam-Overdrive.flac','w',R,2,subtype='PCM_24') as out:
 out.title=title;out.artist='The Bionic Beavers';out.write(mix)
print(dur,abs(mix).max(),mix.std(),[len(a) for a in events])
mf=md.MidiFile(ticks_per_beat=480);tempo=md.MidiTrack();mf.tracks.append(tempo);last=0
for b,(sec,i,key,bpm) in enumerate(bars):
 if i==0 or bpm!=bars[b-1][3]:
  tempo.append(md.MetaMessage('set_tempo',tempo=md.bpm2tempo(bpm),time=b*1920-last));last=b*1920
  tempo.append(md.MetaMessage('marker',text=parts[sec][0]));print(parts[sec][0],round(starts[b],3))
for j,ev in enumerate(events):
 tr=md.MidiTrack();mf.tracks.append(tr);tr.append(md.MetaMessage('track_name',name=names[j]))
 channel=[0,1,2,3,4,9,9,9,5,6,7][j]
 tr.append(md.Message('program_change',channel=channel,program=programs[j]))
 msgs=[]
 next_on={}
 for t,k,d,g in sorted(ev,reverse=True):
  end=min(t+d,next_on.get(k,t+d))
  if end>t:msgs.extend([(t,1,k,g),(end,0,k,0)])
  next_on[k]=t
 last=0
 for t,on,k,g in sorted(msgs):
  tr.append(md.Message('note_on' if on else 'note_off',channel=channel,note=k,velocity=g,time=t-last));last=t
mf.save('Dam-Overdrive.mid')

fps=25
count=math.ceil(dur*fps)
power=np.array([np.pad(a,(0,count*1764-len(a))).reshape(-1,1764).std(1) for a in channels])
np.savez('dam.npz',power=power,starts=starts,sections=[a[0] for a in bars],bpm=[a[3] for a in bars])
