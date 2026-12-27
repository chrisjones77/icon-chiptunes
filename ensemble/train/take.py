"""Verify the five independent QNX receivers against sender receipts and VRAM."""
from pathlib import Path
import csv,json,re,subprocess as sp,sys
import numpy as np
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'wall'))
sys.argv.append('--native')
import export as wall
lab='--lab' in sys.argv
base=wall.wall=root/('build/synth' if '--synth' in sys.argv else 'build/groove' if '--groove' in sys.argv else 'build/lab' if lab else 'build/train')
cap=wall.cap=wall.band.cap=base/'stage/build/capture'
ids=[24,16,17,18,19,20,21,22,23,25,26,27,28,29,30,31,32,33,34,35,36]
slots=[8,16,9,17,13,21,14,22,15,23,10,11,12,18,19,20,25,26,27,28,29]
scope=[0,1,5,6,7]
info=[2,4,24,30,31]
assert sorted(slots+scope+info+[3])==list(range(32))
page=np.dtype([('pal','<u2',16),('fb','u1',(240,160))])
single=[('us','<u8'),('screen',page)]
if lab:
    ids+=list(range(37,47))
    slots+=scope+info
    assert len(set(ids+[1]))==len(set(slots+[3]))==32
def lex():
    return np.memmap(cap/'1.rgb',mode='r',dtype='u1').reshape(-1,240,320,3)
def unit(n):
    if lab:return np.memmap(cap/f'{n}.unit',mode='r',dtype=single)
    return np.memmap(cap/f'{n}.unit',mode='r',dtype=[('us','<u8'),('screens',page,(3,))])
def decode(r,k):
    # Read the actual decimal digits in the right and left source rows.
    font=(root.parent/'icon/wrbg-pipe-release/qnx/font.h').read_text()
    glyphs=re.findall(r'\{([\d, ]+)\}',font)[26:36]
    assert len(glyphs)==10
    g=np.array([[int(a) for a in s.split(',')] for s in glyphs])
    bits=((g[:,:,None]>>np.arange(4,-1,-1))&1).astype(bool)
    fontmap={b.tobytes():i for i,b in enumerate(bits)}
    fontmap[np.zeros_like(bits[0]).tobytes()]=None
    vals=[]
    y=2*(46+46*k)
    for a in r['screens'][:,1]['fb']:
        b=(a[y:y+28:4,6:30:2]&15)==(5 if k else 7)
        if not k:b=(a[y:y+28:4,6:30:2]&15)>1
        x=fontmap[b[:,:5].tobytes()]
        z=fontmap[b[:,6:11].tobytes()]
        vals.append(x if z is None else x*10+z)
    return vals
def verify():
    first,tiles=wall.verify()
    log=cap/'receipt.txt'
    tx={int(n):int(c) for n,c in re.findall(r'TX (\d+) sent=826 check=(\d+)',log.read_text())}
    assert len(tx)==10
    stats=[]
    readings=[]
    for j in range(5):
        n=j+32
        path=cap/f'r{n}'
        sp.run([root.parents[1]/'icon-emu/target/release/icon-cli','disk',cap/'results.img','get','/pipe/'+path.name,path],check=True,stdout=sp.DEVNULL)
        line=path.read_bytes().replace(b'\x1e',b'\n').decode()
        print(line.strip())
        with log.open('a') as stream:stream.write(line)
        m=re.fullmatch(fr'UNIT {n} pairs=826 rx=826,826 checks=(\d+),(\d+) error=0',line.strip())
        assert m,line
        r=unit(n)
        assert len(r)==826 and np.all(np.diff(r['us'].astype(float))>0)
        pal=r["screens"]["pal"]
        assert np.all(pal==pal[0,0]) and len(set(pal[0,0]))==16
        pair=[]
        for k in range(2):
            x=ids[2*j+k]
            values=decode(r,k)
            pair.append(values)
            check=0
            for f,v in enumerate(values):check=(check*33^(101*f+v))&65535
            assert check==int(m[k+1])==tx[x] and len(set(values))>2,(n,x,check,tx[x])
        sp.run([base/'check-unit',cap/f'{n}.unit',str(j)],input=np.array(pair,dtype='u1').T.tobytes(),check=True)
        delay=r['us'].astype(float)-np.arange(826)*200000-max(first[2*j:2*j+2])
        for f,us in enumerate(r['us']):
            readings.append((n,f,int(us),round(delay[f]/1000,3),ids[2*j],pair[0][f],ids[2*j+1],pair[1][f]))
        stats.append(dict(node=n,sources=ids[2*j:2*j+2],pairs=len(r),ms_from_scheduled_block=np.round(np.percentile(delay,[0,50,95,100])/1000,2).tolist()))
    with (cap/'readings.csv').open('w',newline='') as file:
        table=csv.writer(file)
        table.writerow(['unit','sequence','display_us','after_score_ms','node_a','level_a','node_b','level_b'])
        table.writerows(readings)
    print(stats)
    (cap/'links.json').write_text(json.dumps(stats,indent=2))
    wall.band.audio(first)
if __name__=='__main__':
    if lab:
        sys.path.insert(0,str(root/'lab'))
        import verify as checks
        checks.verify(sys.modules[__name__])
    else:verify()
