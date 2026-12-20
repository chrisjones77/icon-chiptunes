from pathlib import Path
import numpy as np,subprocess as sp,json
b=Path(__file__).resolve().parents[1]/'build/ten/take/build/capture'
def read(path,rate=22050):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a','-ar',str(rate),'-f','f32le','-']),dtype='<f4')
mp4=b/'Pipe-Ten.mp4'
streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',mp4]))['streams']
assert len(streams)==2
assert int(streams[0]['nb_frames'])==2535
assert (streams[0]['width'],streams[0]['height'])==(1920,1080)
assert streams[1]['channels']==2
assert abs(float(streams[0]['duration'])-float(streams[1]['duration']))<.05
meta=json.loads((b/'mix.json').read_text())
mix=read(b/'Pipe-Ten.wav').reshape(-1,2)
out=np.zeros(mix.shape)
for i,r in enumerate(meta['roles']):
 x=np.fromfile(b/f"{r['node']}.f32",'<f4')[:len(mix)]
 gain=r['gain']
 flac=read(b/f'{i}.flac')
 assert np.max(abs(flac-x*gain))<.00004
 out+=x[:,None]*np.array(r['pair'])*gain
assert np.max(abs(out-mix))<2e-6
aac=read(mp4,44100)
assert np.max(abs(aac))<1
print('PCM and FLAC zero-shift reconstruction passed',len(mix),'AAC peak',abs(aac).max(),flush=True)
print('1080p AVC + AAC, 2535 frames',streams[1]['duration'])
