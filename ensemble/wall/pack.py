"""Build six independent QNX animation banks from the original SCADA drawing code."""
from pathlib import Path
import ctypes,ctypes.util,sys,struct,json
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
out=root/'build/wall'
art=root.parent/'icon/wrbg-pipe-release'
sys.path.insert(0,str(art/'assets'))
import render as film
from scipy.io.wavfile import read
lib=ctypes.CDLL(ctypes.util.find_library('lz4') or '/opt/homebrew/opt/lz4/lib/liblz4.dylib')
def compress(x):
    buf=ctypes.create_string_buffer(lib.LZ4_compressBound(len(x)))
    n=lib.LZ4_compress_HC(x,buf,len(x),len(buf),10)
    assert n
    return buf.raw[:n]
colors=np.load(art/'build/reference-frames.npz')['palette'].astype('i4')
rgb=np.indices((32,32,32)).reshape(3,-1).T*8+4
lut=(((rgb[:,None]-colors)**2*np.array([1,1.25,.8])).sum(axis=2)).argmin(axis=1).astype('u1')
rate,a=read(root/'build/ten/take/build/capture/Pipe-Ten.wav')
audio=a.mean(axis=1)/2147483648.
start=json.loads((root/'build/ten/take/build/capture/mix.json').read_text())['first_us'][0]/1e6
stride=int(sys.argv[1])
banks=[[bytearray()] for _ in range(6)]
prior=[[None,None] for _ in range(6)]
frames=[]
def encode(k,x,index):
    old=prior[k][index%2]
    prior[k][index%2]=x
    blob=None
    if old is not None:
        pos=np.flatnonzero(x!=old)
        if not len(pos):return b''
        gaps=np.flatnonzero(np.diff(pos)>5)
        starts=pos[np.r_[0,gaps+1]]
        ends=pos[np.r_[gaps,len(pos)-1]]+1
        patches=b''.join(struct.pack('<HH',s,e-s)+x[s:e].tobytes() for s,e in zip(starts,ends))+bytes(4)
        if len(patches)<38400:blob=compress(patches)
    if blob is None or len(blob)>2500:
        full=compress(x.tobytes())
        if blob is None or len(full)<len(blob):return full,True
    return blob,False
for i,tick in enumerate(range(0,3304,stride)):
    t=tick/20
    at=int((start+t)*rate)
    amp=min(1.,np.mean(abs(audio[at:at+rate//15]))*6)
    img=film.draw_frame(t,amp).resize((960,480),Image.Resampling.NEAREST)
    c=np.asarray(img,dtype='u2')>>3
    v=lut[(c[:,:,0]<<10)+(c[:,:,1]<<5)+c[:,:,2]]
    pix=v[:,::2]|(v[:,1::2]<<4)
    frames.append(pix)
    for k in range(6):
        y,x=240*(k//3),160*(k%3)
        data,full=encode(k,pix[y:y+240,x:x+160].flatten(),i) or (b'',False)
        b=banks[k]
        if len(b[-1])+2+len(data)>56500:b.append(bytearray())
        b[-1].extend(struct.pack('<H',len(data)+32768*full)+data)
print('frames',len(frames),'bytes',[sum(map(len,b)) for b in banks],flush=True)
np.savez_compressed(out/'tiles.npz',packed=np.stack(frames),stride=stride,colors=colors)
header=f'#define FRAMES {len(frames)}\n#define STRIDE {stride}\nstatic unsigned sizes[6][12]={{\n'
for k,bs in enumerate(banks):
    assert len(bs)<=12
    header+='{'+','.join(f'{len(x)}U' for x in bs)+'},\n'
    for j,b in enumerate(bs):(out/f'v{k}{j}').write_bytes(b)
(out/'tiles.h').write_text(header+'};\n')
