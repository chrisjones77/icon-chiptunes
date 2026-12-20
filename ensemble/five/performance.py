"""Check final video cells against raw guest pages on the recording clock."""
from pathlib import Path
import subprocess as sp
import numpy as np

# Physical order from the documented screen map, independent of the compositor.
GRID=(37,38,42,1,43,39,40,41,24,17,26,27,28,19,21,23,
      16,18,29,30,31,20,22,25,44,32,33,34,35,36,45,46)
PAGE=np.dtype([('us','<u8'),('palette','<u2',16),('fb','u1',(240,160))])

def reference(folder):
    pages={}
    for n in GRID:
        if n==1:continue
        ext='meter' if n<26 else 'tile' if n<32 else 'unit'
        pages[n]=np.memmap(folder/f'{n}.{ext}',mode='r',dtype=PAGE)
    server=np.memmap(folder/'1.rgb',mode='r',dtype='u1').reshape(-1,240,320,3)
    # Wall records server RGB in the same pass as each timestamped meter.
    stamps=pages[24]['us']
    assert np.all(np.diff(stamps.astype(float))>0)
    assert np.all(np.abs(stamps-(np.arange(len(stamps))*3+1)*1e6/15)<1000)
    for n in range(16,26):assert np.array_equal(pages[n]['us'],stamps)
    assert len(server)>=len(stamps)
    # Include the first chorus, scene changes, final chorus and last sung bar.
    frames=[15,60,120,205,270,340,410,478,550,620,710,780,820]
    refs={}
    for f in frames:
        us=f*200000
        i=np.searchsorted(stamps,us,side='right')-1
        assert 0<=i<len(stamps)-1
        refs[f]={1:server[i]}
        for n,p in pages.items():
            j=np.searchsorted(p['us'],us,side='right')-1
            assert j>=0,(n,f)
            pal=p[j]['palette'].astype(int)
            lut=np.stack([((pal>>s)&15)*17 for s in (4,8,12)],axis=1).astype('u1')
            a=p[j]['fb']
            refs[f][n]=lut[np.stack([a&15,a>>4],axis=2).reshape(240,320)]
    return refs

def verify(file,refs):
    # Only the upper 720 lines of the syslog cut show guest displays.
    crop='crop=1920:720:0:0,scale=2560:960:flags=bicubic,' if 'Syslog' in file.name else ''
    select='+'.join(f'eq(n,{120+f})' for f in refs)
    args=['ffmpeg','-v','error','-i',file,'-vf',f"select='{select}',"+crop+'format=gray',
          '-fps_mode','passthrough','-f','rawvideo','-']
    data=np.frombuffer(sp.check_output(args),'u1').reshape(len(refs),960,2560)
    levels=[]
    for actual,(f,frame) in zip(data,refs.items()):
        for slot,n in enumerate(GRID):
            y,x=divmod(slot,8)
            sample=actual[y*240+6:y*240+234,x*320+6:x*320+314]
            target=frame[n][6:-6,6:-6]@[.299,.587,.114]
            rho=np.corrcoef(sample.ravel(),target.ravel())[0,1]
            assert rho>.95,(file.name,f,n,rho)
            levels.append(rho)
    print(file.name,'performance crops',len(levels),'minimum correlation',round(min(levels),6))

if __name__=='__main__':
    base=Path(__file__).resolve().parents[1]/'build'
    refs=reference(base/'groove/stage/build/capture')
    for name in ('display.mp4','Five-Bit.mp4','Five-Bit-Syslog.mp4'):
        verify(base/'five'/name,refs)
