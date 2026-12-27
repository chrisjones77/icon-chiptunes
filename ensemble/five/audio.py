"""Title reprise from unshifted guest instruments, then the original performance."""
from pathlib import Path
import numpy as np,subprocess as sp,json,shutil
root=Path(__file__).resolve().parents[1]
from edition import capture as src,out,music,synth
rate=22050
meta=json.loads((src/'mix.json').read_text())
shutil.copyfile(src/'mix.json',out/'mix.json')
mix=0
for i,r in enumerate(meta['roles']):
    pcm=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',src/f'{i}.flac','-f','f32le','-']),'<f4')
    pad=np.zeros(24*rate,'<f4')
    if i>=2:
        pad[12*rate:]=pcm[39*rate:51*rate]
        pad[12*rate:12*rate+2205]*=np.linspace(0,1,2205)
        pad[-13230:]*=np.linspace(1,0,13230)
    x=np.concatenate([pad,pcm])
    mix=mix+x[:,None]*r['pair']
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','22050','-ac','1','-i','-','-sample_fmt','s32',out/f'{i}.flac'],input=x.tobytes(),check=True)
assert np.max(abs(mix))<1 and np.max(abs(mix[12*rate:24*rate]))>.05
sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','22050','-ac','2','-i','-','-c:a',*(['flac','-sample_fmt','s32'] if synth else ['pcm_f32le']),music],input=mix.astype('<f4').tobytes(),check=True)
print(len(mix)/rate,np.max(abs(mix)))
