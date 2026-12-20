from pathlib import Path
import subprocess as sp,json,hashlib,base64
import numpy as np
b=Path(__file__).resolve().parents[1]/'build/five'
def sound(p):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',p,'-map','0:a','-ar','22050','-f','f32le','-']),'<f4').reshape(-1,2)
orig=sound(b.parent/'groove/stage/build/capture/Pipe-Ten.wav')
mix=sound(b/'mix.wav')
assert np.max(abs(orig-mix[24*22050:]))<.0001
html=(b/'Five-Bit.html').read_text()
for file in ['display.mp4']+[f'{i}.flac' for i in range(10)]:
    assert base64.b64encode((b/file).read_bytes()).decode() in html
audio=[]
for name,w,h in [('Five-Bit',2560,960),('Five-Bit-Syslog',1920,1080)]:
    file=b/(name+'.mp4')
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))['streams']
    assert (v['width'],v['height'],int(v['nb_frames']))==(w,h,965)
    sp.run(['ffmpeg','-xerror','-v','error','-i',file,'-f','null','-'],check=True)
    audio.append(sound(file))
    for start,end in [(12,24),(24,193)]:
        sl=slice(start*22050,end*22050)
        corr=np.corrcoef(audio[-1][sl].ravel(),mix[sl].ravel())[0,1]
        assert corr>.99
        print(name,start,end,corr)
    print(file.name,hashlib.sha256(file.read_bytes()).hexdigest())
assert np.array_equal(*audio)
title=np.load(b/'title.npy')
for file in ['display.mp4','Five-Bit.mp4','Five-Bit-Syslog.mp4']:
    data=sp.check_output(['ffmpeg','-v','error','-ss','12','-i',b/file,'-frames:v','60','-vf',('crop=1920:720:0:0,' if 'Syslog' in file else '')+'scale=640:240:flags=neighbor','-pix_fmt','rgb24','-f','rawvideo','-'])
    decoded=np.frombuffer(data,'u1').reshape(title.shape)
    def cells(x):
        return x.reshape(60,4,60,8,80,3).transpose(0,1,3,2,4,5)[:,:,:,2:-2,2:-2].astype(float)
    err=np.abs(cells(decoded)-cells(title)).mean(axis=(3,4,5))
    print(file,'worst tile RGB MAE',err.max())
    assert err.max()<15

from performance import reference,verify
refs=reference(b.parent/'groove/stage/build/capture')
for name in ('display.mp4','Five-Bit.mp4','Five-Bit-Syslog.mp4'):
    verify(b/name,refs)
