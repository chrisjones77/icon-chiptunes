"""Q16 local mix. One recorded ICON2 DAC per channel, no replacement audio."""
import base64, json, re, subprocess
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
b=root/'build'/'arcnet'
rate=22050
receipt=(b/'receipt.txt').read_text()
start,last=map(json.loads,re.search(r'DAC us start (\[.*?\]) last (\[.*?\])',receipt).groups())
duration=np.subtract(last,start)
# Shutdown is polled. The independent pulse take measures in-song timing.
assert all(165000000 <= t < 165500000 for t in duration)
assert max(start)-min(start)<1000
for text in ('ticks=3304/3304 passes=1','underruns=0','joined=1 faults=0 control=0'):
    assert receipt.count(text)==4
assert receipt.count('alarms=1')==1
assert re.findall(r"notes=(\d+)",receipt)==["0","595","462","255"]
raw=np.stack([np.fromfile(b/f'{n}.f32',dtype='<f4') for n in range(24,28)])
assert raw.shape[1]>=167*rate and np.isfinite(raw).all()
assert np.min(raw.std(axis=1))>.001
# No channel delays or trims, including in the browser mixer.
assert receipt.count('error=0')==4
assert re.findall(r'BAND probes=(\d+)',receipt)==['18','6','6','6']
assert min(start)>0
# Alarm solo. The backing instruments must leave room for the operator.
alarm=raw[:,110*rate:112*rate]
assert np.max(np.abs(alarm[1:]))<1e-5 and alarm[0].std()>.005
lanes=['Robot + alarm','Mandolin','Guitar','Bass + kit']
balance=np.array([[1,1],[.83,.55],[1.22,1.9],[1.95,1.95]])
stereo=raw.T@balance
gain=.83/np.abs(stereo).max()
mix=np.asarray(stereo*gain,dtype='<f4')
mix.tofile(b/'stereo.f32')
def ff(*args,**kw):
    return subprocess.run(['ffmpeg','-y','-v','error',*map(str,args)],check=True,**kw)
fmt=['-f','f32le','-ar',rate,'-ac',2,'-i',b/'stereo.f32']
ff(*fmt,'-c:a','pcm_s24le',b/'ARCNET-Ensemble.wav')
ff('-i',b/'wall.mp4',*fmt,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-ar',44100,'-b:a','192k','-movflags','+faststart',b/'ARCNET-Ensemble.mp4')
decoded=np.frombuffer(ff('-i',b/'ARCNET-Ensemble.mp4','-map','0:a','-ar',rate,'-f','f32le','-',stdout=subprocess.PIPE).stdout,dtype='<f4').reshape(-1,2)
assert np.abs(decoded).max()<1 and abs(len(decoded)-len(mix))<rate/5
def embed(path):return base64.b64encode(path.read_bytes()).decode()
channels=[]
for i,part in enumerate(raw):
    path=b/f'node-{24+i}.flac'
    ff('-f','f32le','-ar',rate,'-ac',1,'-i','-','-sample_fmt','s16',path,input=np.asarray(part*gain*balance[i].max(),dtype='<f4').tobytes())
    channels.append(dict(name=lanes[i],pair=(balance[i]/balance[i].max()).tolist(),file=embed(path)))
info=dict(launch_us=start,launch_spread_us=max(start)-min(start),last_enabled_us=last,duration_us=duration.tolist(),delay_samples=[0]*4,balance=balance.tolist(),gain=gain,peak=float(abs(mix).max()),aac_decoded_peak=float(abs(decoded).max()),raw_rms=raw.std(axis=1).tolist())
(b/'mix.json').write_text(json.dumps(info,indent=2))
print(info)
template=(root/'console.html').read_text()
(b/'ARCNET-Mixer.html').write_text(template.replace('@@WALL@@',embed(b/'wall.mp4')).replace('@@STEMS@@',json.dumps(channels)))
