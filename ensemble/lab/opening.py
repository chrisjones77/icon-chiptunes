"""One opening edit from the lab capture. Keep the 32 display assignments."""
from pathlib import Path
import sys, subprocess as sp
from functools import lru_cache
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'train'))
sys.argv.append('--lab')
from console_crop import public_command
from take import cap, ids, slots, np, unit, single, lex
out=cap/'review'
out.mkdir(exist_ok=True)
@lru_cache(None)
def still(name,n):
    return Image.frombytes('RGBA',(640,240),(cap/name/f'{n}.rgba').read_bytes()).convert('RGB')
def place(slot,im):
    board.paste(im,((slot%8)*320,(slot//8)*240))
@lru_cache(None)
def loading(k,n):
    # The original fileserver message occupies one line of the blue console.
    frame=still(f'boot{k}-0',n)
    return frame.crop((160,60,480,180)).resize((320,240),0)
@lru_cache(None)
def command(n,lines):
    # Enlarge only the two public shell lines. Exclude all earlier rows.
    src=still('command',n)
    area=src.crop((0,220,208,220+10*lines))
    img=src.crop((600,220,640,240)).resize((320,240),0)
    img.paste(area.resize((304,30*lines),0),(8,90))
    return img
def boot(f):
    console=still('server' if f<86 else 'command',1)
    if f>=86 and '--synth' in sys.argv:console=public_command(console)
    place(3,console.resize((320,240),0))
    for k,n in enumerate(ids):
        # Stagger boot and login. Launch receivers before players as in the rig.
        rank=30-k if k>=16 else 15+k
        if f>=78+rank//2:
            img=command(n,1+int(f>=86+rank//2))
        elif f>=26+k:
            img=still('login',n).resize((320,240),0)
        elif f>=k:
            img=loading(k,n)
        else:continue
        place(slots[k],img)
board=Image.new('RGB',(2560,960),'black')
views=[np.memmap(cap/f"{n}.{'meter' if i<10 else 'tile'}",mode='r',dtype=single) for i,n in enumerate(ids[:16])]+[unit(n) for n in ids[16:]]
server=lex()
def begin(t):
    # Keep the final public shell crop until each board displays its first frame.
    # The recorder samples the server and meters together at (3*j+1)/15 s.
    # Hold the shell at t=0. Sample j=t is still in the future at t/5.
    if t>0:place(3,Image.fromarray(server[t-1]))
    for k,r in enumerate(views):
        j=int(np.searchsorted(r['us'],t*200000,side='right'))-1
        if j<0:continue
        s=r[j]['screen']
        lut=np.stack([(s['pal']>>shift & 15)*17 for shift in (4,8,12)],axis=1).astype('u1')
        a=s['fb']
        place(slots[k],Image.fromarray(lut[np.stack([a&15,a>>4],axis=2).reshape(240,320)]))
if __name__=='__main__':
    assert all(v['us'][0]<2000000 for v in views)
    with sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-s','2560x960','-pix_fmt','rgb24','-r','5','-i','-','-an','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-crf','8',out/'intro.mp4'],stdin=sp.PIPE) as encoder:
        for f in range(130):
            if f<120:boot(f)
            else:begin(f-120)
            encoder.stdin.write(board.tobytes())
        encoder.stdin.close()
        assert encoder.wait()==0
