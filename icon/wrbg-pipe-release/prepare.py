"""Encode the approved master as 16-colour ICON2 frames and sparse byte runs."""
from pathlib import Path
from hashlib import sha256
import json,struct,subprocess,ctypes,ctypes.util
import numpy as np

ROOT=Path(__file__).resolve().parent
B=ROOT/'build'
meta=json.loads((ROOT/'assets/release-receipt.json').read_text())
chap=json.loads((ROOT/'assets/timeline.json').read_text())['chapters']
palette=np.array([[0,17,34],[17,34,51],[68,221,221],[238,255,238],[51,85,102],[85,119,153],[102,153,170],[255,204,85],[102,68,51],[119,238,136],[255,102,119],[238,102,221],[68,119,238],[221,170,119],[34,68,68],[68,51,68]])
rgb=np.indices((32,32,32)).reshape(3,-1).T*8+4
lut=(((rgb[:,None]-palette)**2*np.array([1,1.25,.8])).sum(axis=2)).argmin(axis=1).astype('u1')
lib=ctypes.CDLL(ctypes.util.find_library('lz4') or '/opt/homebrew/opt/lz4/lib/liblz4.dylib')
def compress(x):
    buf=ctypes.create_string_buffer(lib.LZ4_compressBound(len(x)))
    n=lib.LZ4_compress_default(x,buf,len(x),len(buf))
    assert n
    return buf.raw[:n]
def main():
    assert sha256((B/'reference.mp4').read_bytes()).hexdigest()==meta['master']['sha256']
    starts={round(c['start']*20) for c in chap}
    beats=sorted(starts|set(range(0,3304,5))|{round(s*20) for s in (47.64,81.9,141.02)})
    times={int(np.ceil(t*24/20-1e-8)):t for t in beats}
    proc=subprocess.Popen(['ffmpeg','-v','error','-i',str(B/'reference.mp4'),'-an','-vf','scale=320:180:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    frames=[]
    for i in range(3965):
        raw=proc.stdout.read(320*180*3)
        if not raw:break
        if i not in times:continue
        x=np.frombuffer(raw,'u1').reshape(180,320,3).astype('u2')>>3
        v=lut[(x[:,:,0]<<10)+(x[:,:,1]<<5)+x[:,:,2]]
        frames.append((times[i],(v[:,::2]|(v[:,1::2]<<4)).flatten()))
    proc.stdout.close();assert proc.wait()==0
    # Use the same transaction at every chapter boundary. Other frames carry
    # changes only, so pauses and forward playback do no redundant drawing.
    stride=10  # one source frame per half-second, plus cuts and title cues
    selected=[(t,x) for t,x in frames if t in starts or t%stride==0 or t in (953,1638,2820)]
    entries=[]; banks=[bytearray()];peak=0
    for t,x in selected:
        key=t in starts
        if key:
            data=x.tobytes()
        else:
            pos=np.flatnonzero(x!=prev)
            groups=np.split(pos,np.flatnonzero(np.diff(pos)>5)+1)
            data=b''.join(struct.pack('<HH',g[0],g[-1]-g[0]+1)+x[g[0]:g[-1]+1].tobytes() for g in groups if len(g))+b'\x00\x00\x00\x00'
            if len(data)>28800:key=True;data=x.tobytes()
        enc=compress(data)
        if len(banks[-1])+len(enc)>16000:banks.append(bytearray())
        entries.append([t,len(banks)-1,len(banks[-1]),len(enc),int(key)])
        banks[-1].extend(enc);peak=max(peak,len(enc))
        prev=x
    total=sum(map(len,banks))
    print(stride,len(entries),total,peak,flush=True)
    (B/'frames.json').write_text(json.dumps(entries))
    for i,blob in enumerate(banks):(B/f'movie{i}').write_bytes(blob)
    names=['movie_tick','movie_bank','movie_off','movie_len','movie_key']
    fields=['unsigned','unsigned char','unsigned','unsigned','unsigned char']
    def arr(decl,values):
        return 'static '+decl+'[]={\n'+',\n'.join(','.join((str(v)+('U' if v>32767 else '') for v in values[i:i+16])) for i in range(0,len(values),16))+'};\n'
    header=f'#define MOVIE_FRAMES {len(entries)}\n#define MOVIE_BANKS {len(banks)}\n'
    for j,name in enumerate(names):header+=arr(fields[j]+' '+name,[e[j] for e in entries])
    header+=arr('unsigned movie_sizes',[len(b) for b in banks])
    header+=arr('unsigned movie_palette',[int((b//17<<12)|(g//17<<8)|(r//17<<4)) for r,g,b in palette])
    (B/'movie.h').write_text(header)
    np.savez_compressed(B/'reference-frames.npz',ticks=np.array([t for t,_ in selected]),packed=np.stack([x for _,x in selected]),palette=palette)
if __name__=='__main__':main()
