"""Read the singer from guest pixels, compare with recorded vocal DAC windows."""
from pathlib import Path
import re,json,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'train'))
sys.argv+=['--lab','--groove']
from take import single,cap,base
original=root/'build/lab/stage/build/capture'
cast=re.findall('"([A-Z]{6})"',(root/'native/scene.h').read_text().split('static char *cast[]=')[1].split('};')[0])
cuts=[c['tick'] for c in json.loads((base/'chapters.json').read_text())]
assert len(cast)==len(cuts)==23
def singer(folder):
    start=json.loads((folder/'mix.json').read_text())['first_us'][0]
    audio=np.fromfile(folder/'24.f32',dtype='<f4')
    tiles=[np.memmap(folder/f'{n}.tile',mode='r',dtype=single) for n in range(26,32)]
    result={}
    for f in range(826):
        scene=int(np.searchsorted(cuts,f*4,side='right'))-1
        actors='HBDRPQ' if scene==19 and f*4>=2924 else cast[scene]
        if 'H' not in actors or scene==14:continue
        tile=actors.index('H')
        fb=tiles[tile][f]['screen']['fb'][::2]&15
        brim=np.flatnonzero(fb[40:61,44]==9)
        assert len(brim)>=5,(f,tile)
        mouth=40+brim[0]-3+24
        col=fb[mouth:mouth+16,72]
        height=np.flatnonzero(~np.isin(col,[0,5,9]))[0]
        a=round((start/1e6+f*.2)*22050)
        rms=np.sqrt(np.mean(audio[a:a+4410]**2))
        result[f]=(int(height),float(rms),tile)
    return result
def harmonies(folder):
    # Detect jackets, then the actual red lip pixels on each of the three
    # singers. No access to the cue table or programmed mouth amplitudes.
    start=json.loads((folder/'mix.json').read_text())['first_us'][1]
    audio=np.fromfile(folder/'16.f32',dtype='<f4')
    tiles=[np.memmap(folder/f'{n}.tile',mode='r',dtype=single) for n in (30,31)]
    poses=[]
    for f in range(826):
        for k,r in enumerate(tiles):
            pixels=r[f]['screen']['fb'][::2]&15
            if list(pixels[96,[17,68,119]])!=[12,7,13]:continue
            heights=[]
            for x in [29,80,131]:
                region=pixels[48:86,x-10:x+11]
                heights.append(int(np.count_nonzero(np.any(region==9,axis=1))))
            assert all(2<=h<=9 for h in heights),(f,heights)
            a=round((start/1e6+f*.2)*22050)
            rms=float(np.sqrt(np.mean(audio[a:a+4410]**2)))
            poses.append([f,k+30,*heights,rms])
    a=np.array(poses)
    # Check every entrance and exit against the backing PCM independently.
    pcm=np.fromfile(root/'build/ten/ref1.pcm',dtype='<i2').reshape(826,1280)
    levels=np.sqrt(np.mean(pcm.astype(float)**2,axis=1))
    sounding=np.rint(15*(levels/np.sort(levels)[-10])**.7)>2
    expected=np.flatnonzero(np.convolve(sounding,[1,1,1],mode='same'))
    expected=[i for i in expected if not cuts[14]<=4*i<cuts[15]]
    assert [row[0] for row in poses]==expected, (len(poses),len(expected))

    result=[round(float(np.corrcoef(a[:,i],a[:,5])[0,1]),4) for i in [2,3,4]]
    (folder/'harmony.csv').write_text('frame,node,left,center,right,backing_rms\n'+''.join(','.join(map(str,row))+'\n' for row in poses))
    return dict(trio_frames=len(a),mouth_vs_backing_rms=result)

def stats(folder):
    values=singer(folder)
    h,rms,_=np.array(list(values.values())).T
    changes={i['node']:i['changes'] for i in json.loads((folder/'links.json').read_text())}
    latency={i['node']:i['ms_after_block'] for i in json.loads((folder/'links.json').read_text()) if i['node']<37}
    return dict(poses=len(h),mouth_vs_lead_rms=round(float(np.corrcoef(h,rms)[0,1]),4),outfall_changes=changes[46],unit_latency_ms=latency),values
if __name__=='__main__':
    old,_=stats(original)
    print(old,flush=True)
    if '--baseline' in sys.argv:sys.exit()
    new,poses=stats(cap)
    new.update(harmonies(cap))
    print(new,flush=True)
    assert new['mouth_vs_lead_rms']>.8 and new['outfall_changes']>old['outfall_changes']
    assert min(new["mouth_vs_backing_rms"])>.8
    (cap/'motion.json').write_text(json.dumps(dict(before=old,after=new),indent=2))
    (cap/'poses.csv').write_text('frame,opening,lead_rms,tile\n'+''.join(f'{i},{h},{r:.6f},{k}\n' for i,(h,r,k) in poses.items()))
