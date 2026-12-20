"""Check physical display captures, all relay stages and the LEXICON receipt."""
import json,re,subprocess as sp
import numpy as np

def verify(t):
    first,_=t.wall.verify()
    log=t.cap/'receipt.txt'
    tx={int(n):int(c) for n,c in re.findall(r'TX (\d+) sent=826 check=(\d+)',log.read_text())}
    assert len(tx)==10
    def receipt(n):
        path=t.cap/f'r{n}'
        sp.run([t.root.parents[1]/'icon-emu/target/release/icon-cli','disk',t.cap/'results.img','get','/pipe/'+path.name,path],check=True,stdout=sp.DEVNULL)
        line=path.read_bytes().replace(b'\x1e',b'\n').decode().strip()
        print(line,flush=True)
        with log.open('a') as stream:stream.write(line+'\n')
        return line
    assert receipt(1)=='TOP reports=415 reads=8260 error=0'
    stats=[]
    for j in range(5):
        a,b=t.ids[2*j:2*j+2]
        for role in range(3):
            n=32+j+role*5
            assert receipt(n)==f'UNIT {n} pairs=826 rx=826,826 checks={tx[a]},{tx[b]} error=0'
            r=t.unit(n)
            stride=1 if role==0 else 2
            assert len(r)==826//stride and np.all(np.diff(r['us'].astype(float))>0)
            pal=r['screen']['pal']
            assert np.all(pal==pal[0]) and len(set(pal[0]))==16
            changes=int(np.count_nonzero(np.any(r['screen']['fb'][1:]!=r['screen']['fb'][:-1],axis=(1,2))))
            assert changes>0,n
            delay=r['us'].astype(float)-np.arange(stride-1,826,stride)*200000-max(first[2*j:2*j+2])
            stats.append(dict(node=n,sources=[a,b],flips=len(r),changes=changes,ms_after_block=np.round(np.percentile(delay,[0,50,95,100])/1000,2).tolist()))
    for n in t.ids[:10]:
        r=np.memmap(t.cap/f'{n}.meter',mode='r',dtype=t.single)
        assert len(r)>820 and np.all(np.diff(r['us'].astype(float))>0)
    frames=t.lex()
    assert len(frames)==845
    assert len(set(x.tobytes() for x in frames[10:820:5]))>100
    (t.cap/'links.json').write_text(json.dumps(stats,indent=2))
    t.wall.band.audio(first)

def verify_movie(folder):
    """Compare decoded movie luminance to each active display at three cues."""
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'train'))
    import take as t
    assert t.lab and t.cap==folder
    rgb=t.lex()
    # Native 4x4 logical pixels and original WRBG glyphs on the server.
    font=(t.root.parent/'icon/wrbg-pipe-release/qnx/font.h').read_text()
    glyphs=re.findall(r'\{([\d, ]+)\}',font)[26:36]
    patterns={}
    for digit,glyph in enumerate(glyphs):
        bits=(np.array([int(v) for v in glyph.split(',')])[:,None]>>np.arange(4,-1,-1))&1
        patterns[bits.astype(bool).tobytes()]=str(digit)
    def total(frame):
        digits=[]
        for j in range(4):
            x=4*(47+j*6)
            pixels=frame[208:236:4,x:x+20:4,0]>200
            digits.append(patterns.get(pixels.tobytes(),'?'))
        return int(''.join(digits)) if '?' not in digits else None
    # Reports can still arrive during the recorder's post-song disk flush.
    counts=[v for frame in rgb[150:] if (v:=total(frame)) is not None]
    assert len(set(counts))>60 and 8200<=counts[-1]<=8260
    print('Last complete on-screen count',counts[-1], 'final receipt 8260')
    levels=[]
    for frame in (205,478,710):
        actual=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-ss',str(24+frame/5),'-i',folder/'Pipe-Lab.mp4','-frames:v','1','-pix_fmt','gray','-f','rawvideo','-']),dtype='u1').reshape(960,2560)
        def compare(slot,source):
            y,x=divmod(slot,8)
            crop=actual[y*240+6:y*240+234,x*320+6:x*320+314]
            ref=source[6:-6,6:-6]@[.299,.587,.114]
            corr=np.corrcoef(crop.ravel(),ref.ravel())[0,1]
            assert corr>.97,(frame,slot,corr)
            levels.append(corr)
        stamps=np.memmap(folder/'24.meter',mode='r',dtype=t.single)['us']
        i=np.searchsorted(stamps,frame*200000,side='right')-1
        assert i>=0 and stamps[i] <= frame*200000
        compare(3,rgb[i])
        for k,n in enumerate(t.ids):
            kind='meter' if k<10 else 'tile' if k<16 else 'unit'
            r=np.memmap(folder/f'{n}.{kind}',mode='r',dtype=t.single)
            i=np.searchsorted(r['us'],frame*200000,side='right')-1
            assert i>=0
            page=r[i]['screen']
            pal=page['pal'].astype(int)
            lut=np.stack([(pal>>s & 15)*17 for s in (4,8,12)],axis=1)
            a=page['fb']
            compare(t.slots[k],lut[np.stack([a&15,a>>4],axis=2).reshape(240,320)])
    print('Verified 96 movie crops, minimum luminance correlation',min(levels))

if __name__=='__main__':
    from pathlib import Path
    import sys
    verify_movie(Path(__file__).resolve().parents[1]/('build/groove' if '--groove' in sys.argv else 'build/lab')/'stage/build/capture')
