import base64,re
from pathlib import Path
import numpy as np, subprocess as sp,json
from scipy.signal import correlate
from scipy.io.wavfile import write
r=22050
def read(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',p,'-vn','-ac','1','-ar',str(r),'-f','f32le','-']),'<f4')
media=Path.home()/'Downloads/Media'
orig=read(media/'Audio/Quantize Something Blue (Chiptune Instrumental Remix).mp3')
film=read(media/'Video/QSB-Chiptune-Cut.mp4')
cc=correlate(film,orig)
print('offset samples, correlation',cc.argmax()-len(orig)+1,cc.max()/np.linalg.norm(orig)/np.linalg.norm(film))
assert cc.argmax()==len(orig)-1 and len(orig)==round(216.432*r)
t=np.arange(len(orig))/r
def take(root):
 info=json.load(open(root+'build/verification.json'))
 assert 'notes=870 underruns=0' in info['guest']
 x=np.fromfile(root+'build/speaker.f32','<f4')
 return np.interp((t*info['clock_scale']+info['onset_offset'])*r,np.arange(len(x)),x)
mix=take('')
solo=take('solo/')
parts=json.load(open('build/parts.json'))
adds=json.load(open('build/recovered.json'))
lanes=[[[a,b,p,[a,b,p] in adds] for a,b,p in parts[n]] for n in ('Synth','Keyboard','Bass')]
s,k,b=[np.fromfile('build/'+n,'u1')&127 for n in ('score','harmony','bass')]
assert not np.any((s>0)&(k>0))
def check(a,z,p):
 sl=slice(round((a*.05+.012)*r),round((z*.05-.012)*r))
 x=mix[sl];y=solo[sl]
 win=np.hanning(len(x))
 hz=440*2**((p-69)/12)
 w=win*np.exp(2j*np.pi*hz*np.arange(len(x))/r)
 diff=20*np.log10(abs(w@x)/abs(w@y))
 peak=(np.argmax(abs(np.fft.rfft(win*x,32768))[300:5000])+300)*r/32768
 return [a,z,p,float(diff),float(1200*np.log2(peak/hz)),int(np.any(b[a:z]))]
stats=np.array([check(*n) for n in adds])
print('max level delta dB, max pitch error cents, bass overlaps',abs(stats[:,3]).max(),abs(stats[:,4]).max(),stats[:,5].sum())
print('pitch outliers',stats[abs(stats[:,4])>20][:4])
def passage(i):
 sl=slice(20*i,20*i+160)
 mask=(stats[:,0]>=i*20)&(stats[:,0]<i*20+160)
 return (int(mask.sum()),int(stats[mask,5].sum()),int(np.sum(k[sl]>0)),int(np.sum(b[sl]>0)),i)
print([passage(i) for i in (26,39,43,169)])
print(sorted([passage(i) for i in range(52,209) if passage(i)[2]>=6],reverse=True)[:6])
def loudness(x):
 log=sp.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(r),'-ac','1','-i','-','-af','ebur128','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True,check=True).stderr.decode()
 return float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1])
out=Path('dist/full')
gain=10**((loudness(orig)-loudness(mix))/20)
takes=np.stack([orig,mix*gain,solo*gain])
pcm=np.rint(takes*29000/abs(takes).max()).astype('<i2')
print('final mono loudness', [loudness(x/32768.) for x in pcm])
clips=[]
for a in (26,39,133):
 for x in pcm[:2,a*r:(a+8)*r]:
  y=x.astype(float);y[:220]*=np.linspace(0,1,220);y[-220:]*=np.linspace(1,0,220)
  clips.extend([y,np.zeros(r//2)])
write(out/'Suno-then-Continuity.wav',r,np.concatenate(clips).astype('<i2'))
write(out/'Suno-left-Trio-right.wav',r,pcm[:2].T)
h=Path('player.template').read_text()
for a,b in [('All three follow the same clock and are matched for integrated loudness in mono.','A and B are loudness matched in mono. C isolates the lead at the same gain as B.'),('Suno Synth','Suno original'),('Old lead','Full trio'),('New lead','Solo lead'),('jump(43)">0:43','jump(133)">2:13'),('Eight seconds of Synth MIDI onsets and both ICON lead scores','Eight seconds of ICON Synth, Keyboard and Bass'),('Top row shows Synth MIDI attacks from C4 to E6. The lower rows show the two solo scores. Gold notes on the bottom row mark recovered attacks.','The chart follows the ICON2 arrangement throughout. Gold marks recovered notes. Each instrument has its own pitch range.'),('Start at 0:26 for two missing runs. At 0:39 listen for the six repeated notes. Jump to 0:43 for the next recovered phrase. Both ICON2 takes have Bass and Keyboard muted.','Try 0:26 for the recovered runs and 0:39 for the repeated notes. At 2:13, switch between B and C to hear Bass behind all seven recovered notes in the next eight seconds.'),("choice===k?'#20354b':'#152435'","choice===2&&k>0?'#0d1825':'#20354b'"),("['Synth MIDI','Full trio','Solo lead']","['Synth','Keyboard','Bass']"),("if(k===2)pen.fillStyle=added?\"#f4ca81\":\"#88eed6\";","if(k===0)pen.fillStyle=added?'#f4ca81':'#88eed6';"),('(p-60)*4.6','(p-[60,48,22][k])*[4.6,10,4.6][k]'),("['#f4ca81','#a9c4ff','#88eed6']","['#88eed6','#a9c4ff','#dfa6ff']")]:h=h.replace(a,b)
(out/'Compare.html').write_text(h.replace('NOTEDATA',json.dumps(lanes)).replace('WAVEDATA',base64.b64encode(pcm.tobytes()).decode()))
