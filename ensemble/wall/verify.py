"""Check both MP4 exports and verify that the ten recorded channels were mixed unshifted."""
import sys
from pathlib import Path
import numpy as np,subprocess as sp,json
folder=Path(__file__).resolve().parents[1]/('build/groove' if '--groove' in sys.argv else 'build/lab' if '--lab' in sys.argv else 'build/train' if '--train' in sys.argv else 'build/grid' if '--grid' in sys.argv else 'build/plant' if '--plant' in sys.argv else 'build/opera' if '--native' in sys.argv else 'build/wall')/'stage/build/capture'
def read(path,rate=22050):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a','-ar',str(rate),'-f','f32le','-']),dtype='<f4')
meta=json.loads((folder/'mix.json').read_text())
mix=read(folder/'Pipe-Ten.wav').reshape(-1,2)
out=np.zeros(mix.shape)
for i,r in enumerate(meta['roles']):
    x=np.fromfile(folder/f"{r['node']}.f32",'<f4')[:len(mix)]
    gain=r['gain']
    assert np.max(abs(read(folder/f'{i}.flac')-x*gain))<.00004
    out+=x[:,None]*np.array(r['pair'])*gain
assert np.max(abs(out-mix))<2e-6
print('Unshifted stereo and ten FLAC channels verified')
for name in (['Pipe-Lab'] if '--lab' in sys.argv else ['Pipe-Train'] if '--train' in sys.argv else ['Pipe-Grid'] if '--grid' in sys.argv else ['Pipe-Plant'] if '--plant' in sys.argv else ['Pipe-Wall','Pipe-Continuous']):
    mp4=folder/(name+'.mp4')
    v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',mp4]))['streams']
    if '--lab' in sys.argv or '--grid' in sys.argv or '--train' in sys.argv:
        assert (int(v['nb_frames']),v['width'],v['height'])==(965 if '--train' in sys.argv or '--lab' in sys.argv else 3860,2560,960)
        actual=read(mp4).reshape(-1,2)
        assert np.max(abs(actual[:23*22050]))<1e-5
        via=actual[24*22050:24*22050+len(mix)]
        assert np.corrcoef(via.ravel(),mix.ravel())[0,1]>.99
        print('Verified 24-second lead-in and stereo alignment')
    else:
        assert int(v['nb_frames'])==3380 and (v['width'],v['height'])==(1920,1080)
    assert a['channels']==2 and abs(float(v['duration'])-float(a['duration']))<.05
    peak=np.max(abs(read(mp4,44100)))
    assert .1<peak<1
    print(name,v['nb_frames'],a['duration'],peak)
