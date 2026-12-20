"""Read only original guest pixels. No host text, graphics or level synthesis."""
from take import *
from PIL import Image
from functools import lru_cache
@lru_cache(None)
def rgba(name,n):
    return Image.frombytes('RGBA',(640,240),(cap/name/f'{n}.rgba').read_bytes()).convert('RGB')
def place(i,im):
    board.paste(im,(i%8*320,i//8*240))
def boot(frame):
    # The final shell lines and login screen come from disjoint captures.
    # Never include the private rows between those two events.
    place(3,rgba('server' if frame<89 else 'command',1).resize((320,240),0))
    for k,n in enumerate(ids):
        at=(frame-8)*(94 if lab else 63)//52-k*3
        if at<0:continue
        if frame<60:
            im=rgba(f'boot{k}-{min(at,2)}',n).resize((320,240),0)
        else:
            im=rgba('login',n).resize((320,240),0)
            if frame>=85:
                term=rgba('command',n)
                if lab:
                    # Preserve the native console. Mask every changed row
                    # between the pre-authentication screen and launch.
                    im=term.copy()
                    before=rgba('login',n)
                    for y in range(0,220,10):
                        row=(0,y,640,y+10)
                        if term.crop(row).tobytes()!=before.crop(row).tobytes():
                            im.paste(term.getpixel((639,239)),row)
                    if frame<90:im.paste(term.getpixel((639,239)),(0,230,640,240))
                    place(slots[k],im.resize((320,240),0))
                    continue
                im.paste(term.crop((0,220,320,230)),(0,215))
                if frame>=90:im.paste(term.crop((0,230,320,240)),(0,225))
        place(slots[k],im)
def picture(r):
    a=r['fb']
    return Image.fromarray(lut[r['pal']>>4][np.stack((a&15,a>>4),axis=2).reshape(240,320)])
def draw(t):
    if t<0:return boot(t+120)
    us=t*200000
    if lab:
        if t==0:board.paste((0,0,0),(0,0,2560,960))
        # The LEXICON returns to its console after the last report.
        # Hold the last native monitoring frame just like each workstation.
        if t>0 and np.array_equal(server[t-1,0,0],server[0,0,0]):
            place(3,Image.fromarray(server[t-1]))
    for k,r in enumerate(views):
        j=int(np.searchsorted(r['us'],us,side='right'))-1
        if j<0:continue
        entry=r[j]
        if lab or k<16:place(slots[k],picture(entry['screen']))
        else:
            for slot,screen in zip((slots[k],scope[k-16],info[k-16]),entry['screens']):
                place(slot,picture(screen))
board=Image.new('RGB',(2560,960),'black')
lut=np.array([((n&15)*17,((n>>4)&15)*17,((n>>8)&15)*17) for n in range(4096)],'u1')
views=[np.memmap(cap/f"{n}.{'meter' if i<10 else 'tile'}",mode='r',dtype=[('us','<u8'),('screen',page)]) for i,n in enumerate(ids[:16])]+[unit(n) for n in ids[16:]]
if lab:server=lex()
if '--preview' in sys.argv:
    for t in [-24,10,206]:
        draw(t)
        board.resize((1440,540)).save(base/f'test{t}.png')
else:
    out=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','2560x960','-pix_fmt','rgb24','-r','5','-i','-','-an','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-crf','12','-movflags','+faststart',cap/'display.mp4'],stdin=sp.PIPE)
    for t in range(-120,845):
        draw(t)
        out.stdin.write(board.tobytes())
    out.stdin.close()
    assert out.wait()==0
