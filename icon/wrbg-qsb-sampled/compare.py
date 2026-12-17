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
def loudness(x):
 log=sp.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(r),'-ac','1','-i','-','-af','ebur128','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True,check=True).stderr.decode()
 return float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1])
out=Path('dist')
takes=[]
for x in (orig,take('../wrbg-qsb-continuity/'),take('')):
 takes.append(x*10**((-20-loudness(x))/20))
takes=np.stack(takes)
pcm=np.rint(takes*29000/abs(takes).max()).astype('<i2')
print([loudness(x/32768.) for x in pcm])
clips=[]
for a in (26,39,133):
 for x in pcm[:,a*r:(a+8)*r]:
  y=x.astype(float);y[:220]*=np.linspace(0,1,220);y[-220:]*=np.linspace(1,0,220)
  clips.extend([y,np.zeros(r//2)])
write(out/'Suno-Continuity-Sampled.wav',r,np.concatenate(clips).astype('<i2'))
write(out/'Sampled.wav',r,pcm[2])
(out/'Compare.html').write_text(Path('player.template').read_text().replace('WAVEDATA',base64.b64encode(pcm.tobytes()).decode()))
