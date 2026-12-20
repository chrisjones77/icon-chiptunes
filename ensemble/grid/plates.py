"""Condense startup and compose the recorded terminals and 16 captured pages."""
from take import *
from PIL import Image,ImageDraw,ImageFont
import subprocess as sp,functools,math,textwrap
snap=cap if (cap/'command/24.rgba').exists() else base/'prologue/build/capture'
blue='#83ccff'; mint='#60f2cb';amber='#ffcf67';pink='#ff88a6';dim='#86a7c0';white='#e6f4ff';bg='#081626'
col=[blue,mint,amber,pink,'#bf9dff']
@functools.lru_cache(None)
def font(size):return ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',size)
def text(x,y,s,size=18,color=white):
    d.text((x,y),str(s),fill=color,font=font(size),anchor='lt')
def tile(n,title,ink=mint):
    global d,im,slot
    slot=n
    im=Image.new('RGB',(320,240),bg)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,319,38),'#152e43')
    text(13,11,title,18,ink)
def save():
    board.paste(im,(slot%8*320,slot//8*240))
def bar(x,y,w,h,v,c):
    d.rectangle((x,y,x+w,y+h),'#18354b')
    if v>0:d.rectangle((x,y,x+int(w*min(v,1)),y+h),c)
def stats(p):
    t,n,arr=(cap/p/'stats').read_text().split(' ',2)
    return float(t),int(n),json.loads(arr)[1:]
def command(i):
    return '/pipe/%s /pipe/r%d %d'%('pipe' if i<10 else 'video',ids[i],i if i<10 else i-10)
@functools.lru_cache(None)
def rgba(file):
    return Image.frombytes('RGBA',(640,240),file.read_bytes()).convert('RGB')
def picture(r):
    a=r['fb']
    return Image.fromarray(lut[r['palette']>>4][np.stack((a&15,a>>4),axis=2).reshape(240,320)])
def phase(f):
    if f<10:return ('server'+str(min(5,f*6//10)),'LEXICON POST')
    if f<15:return ('server','SERVER LOGIN')
    if f<20:return ('online','SYSTEM ONLINE')
    if f<60:
        step=(f-20)*48//40
        return (f'boot{step//3}-{step%3}','NETWORK BOOT')
    if f<70:return ('login','QNX LOGIN')
    if f<78:return ('password','AUTHENTICATE')
    if f<85:return ('shell','SHELL READY')
    if f<90:return ('stty','TERMINAL MODE')
    if f<110:return ('command','LOAD PARTS')
    return ('arm'+str(min(arms,(f-110)*(arms+1)//10)),'ARM PLAYERS')
def draw(f):
    tick=f-120
    sec=tick/5
    active=tick>=0
    pos=max(0,sec-epoch)
    step=min(3303,int(pos*20))
    ch=max(i for i,c in enumerate(chapters) if c['tick']<=step)
    phaseid,stage=phase(f) if not active else ('command','PLAYING' if pos<165.2 else 'COMPLETE')
    if active:
        _,packets,activity=net[tick*3]
        count=16
    else:
        _,packets,activity=stats(phaseid)
        count=len(activity)
    level=levels[2*tick] if active else [0]*10
    tile(0,'WRBG  /  ICONET',amber)
    text(14,57,'THE PIPE',46);text(14,119,'SAYS WHO?',46,mint)
    text(15,204,'8 x 4    SCADA CHIPTUNE',19,dim);save()
    tile(1,'01   LEXICON  /  QNX',mint)
    if f<20:
        lines=[s.strip() for s in (cap/phaseid/'1.txt').read_text().splitlines() if s.strip() and '?' not in s]
        if phaseid=='online':lines=['Login: ****','Password: ****','$']
        for j,s in enumerate(lines[-8:]):text(10,49+22*j,s[:34],14,mint)
    else:
        text(12,56,'$ ls /pipe' if f>=70 else 'ICON Series SSW 4.10.05',19,mint)
        if f>=70:
            for j,s in enumerate(directory):text(13,87+j*21,s,15,white)
            text(12,210,'$ _',16,mint)
        else:
            text(12,96,'QNX 2.05b',22);text(12,142,'Serving boot requests',17,dim);text(12,186,'Cluster 1   /   $tty0',18,blue)
    save()
    tile(2,'ARCNET  /  SEGMENT 01',blue)
    text(13,55,f'{packets:,}',38);text(14,103,'PACKETS DELIVERED',16,dim)
    for i,a in enumerate(activity):
        h=max(2,int(69*a/max(1,max(activity))))
        d.rectangle((14+i*18,210-h,26+i*18,210),blue if i<10 else mint)
    save()
    tile(3,'24   BAND COORDINATOR',amber)
    text(14,57,stage,25)
    text(14,105,f'{count:02} / 16 POWERED',20,dim)
    for i in range(16):
        x=14+i%8*37;y=145+i//8*39
        d.rectangle((x,y,x+31,y+30),amber if i==0 and count else mint if i<count else '#21394d')
        text(x+4,y+6,ids[i],18,bg if i<count else dim)
    save()
    tile(4,'TRANSPORT  /  6.4 kHz',mint)
    text(13,61,f'{int(pos)//60:02}:{int(pos)%60:02}',57)
    bar(15,142,287,9,min(pos/165.2,1),mint)
    text(15,182,'STARTUP  /  CONDENSED' if not active else f'BLOCK {step+1:04} / 3304',19,dim);save()
    tile(5,'R02  /  SCENE CUE',pink)
    text(14,53,f'{ch+1:02} / 23' if active else 'STANDBY',24,pink)
    for j,s in enumerate(textwrap.wrap(chapters[ch]['name'] if active else stage,18)):text(14,94+j*27,s,23)
    for j,s in enumerate(textwrap.wrap(chapters[ch]['action'] if active else 'Awaiting the ARCNET count-in.',31)[:3]):text(14,165+j*22,s,15,dim)
    save()
    tile(6,'MIDI  /  NOTE ON',amber)
    for i,name in enumerate(['SYN','KEY','BRS','BAS','DRM','PRC','GTR','FX']):
        text(12,52+i*23,name,15,dim)
        for j in range(25):
            n=step//4-24+j
            if active and sec>=epoch and n>=0 and notes[n,i]:
                d.rectangle((56+10*j,51+i*23,63+10*j,65+i*23),col[(i+2)//2])
    save()
    tile(7,'MIX  /  TEN DACs',blue)
    for i,v in enumerate(level):
        x=17+i*29
        for j in range(15):d.rectangle((x,185-j*9,x+21,191-j*9),col[i//2] if j<15*v else '#18354b')
        text(x,207,ids[i],15,white)
    save()
    for i,n in enumerate(cells):
        if active:
            rec=views[i]
            k=max(0,np.searchsorted(rec['us'],int(sec*1e6),side='right')-1)
            board.paste(picture(rec[k]),(n%8*320,n//8*240))
        else:
            tile(n,f'{ids[i]}   '+names[i],col[i//2] if i<10 else mint)
            if i>=count:text(15,109,'POWER OFF',24,dim)
            elif f<60:
                j=int(phaseid[-1]) if i==count-1 else 2
                pic=rgba(snap/f'boot{i}-{j}'/f'{ids[i]}.rgba')
                im.paste(pic.resize((320,148),0),(0,41))
                text(10,204,f'RX + TX  {activity[i]:05}',17,blue)
            elif f<70:
                im.paste(rgba(snap/'login'/f'{ids[i]}.rgba').resize((320,196),0),(0,40))
            else:
                text(12,53,'Login: ****',16,mint)
                text(12,78,'Password: ****',16,mint)
                if f>=78:text(12,108,'$ _',17)
                if f>=85:
                    # Only the last two lines are public. Login rows are never used here.
                    pic=rgba(snap/'command'/f'{ids[i]}.rgba')
                    im.paste(pic.crop((0,220,240,230)).resize((320,24),0),(0,104))
                if f>=90:
                    im.paste(pic.crop((0,230,240,240)).resize((320,24),0),(0,128))
                    text(12,195,'ENTER  /  LOADING' if f>=110 else 'READY TO EXECUTE',16,dim)
            save()
    tile(24,'SHELL  /  LAUNCH LOG',mint)
    if f<90:
        for j,s in enumerate(['01   Boot LEXICON','02   Network boot','03   Login','04   Set terminal','05   Launch parts','06   Sync clocks']):
            text(12,59+28*j,s,18,mint if f>=[0,20,60,85,90,110][j] else dim)
    else:
        idx=int((f-90)/5)%16
        text(12,58,f'NODE {ids[idx]}   /   '+names[idx],17,blue)
        text(12,100,'$ stty -edit',18)
        text(12,137,'$ '+command(idx),18,amber)
        text(12,194,'COMMAND HISTORY' if active else 'ON CONSOLE',16,dim)
    save()
    tile(30,'VIDEO  /  PAGE FLIPS',blue)
    for j,r in enumerate(views[10:]):
        z=int(np.searchsorted(r['us'],sec*1e6,side='right')) if active else 0
        text(12,58+j*28,26+j,17,dim);bar(48,61+j*28,190,11,z/826,blue);text(252,58+j*28,f'{z:03}',17)
    save()
    tile(31,'SYNC  /  DMA START',mint)
    if sec>=epoch:
        text(12,58,f'{max(first)-min(first)} us',36)
        for j,v in enumerate(first):
            h=3+int(77*(v-min(first))/(max(first)-min(first)))
            d.rectangle((14+j*18,195-h,26+j*18,195),mint if j>=10 else blue)
        text(12,211,'OFFSET FROM FIRST NODE',16,dim)
    else:
        text(12,67,'WAIT FOR 24',28,amber)
        text(12,123,'15 PEERS',21);text(12,164,'3 PROBES EACH',19,dim)
    save()
board=Image.new('RGB',(2560,960),bg)
arms=max(int(p.name[3:]) for p in cap.glob('arm*'))
net=[]
for line in (cap/'network').read_text().splitlines():
    f,n,arr=line.split(' ',2)
    net.append((int(f),int(n),json.loads(arr)[1:]))
assert len(net)==2535
directory=[' '.join(x.split()) for x in (cap/'command/1.txt').read_text().split('$ ls /pipe')[-1].strip().splitlines()[-7:-1]]
assert 'video' in ' '.join(directory)
chapters=json.loads((base/'chapters.json').read_text())
first=json.loads((cap/'mix.json').read_text())['first_us']
epoch=max(first)/1e6
levels=json.loads((base/'levels.json').read_text())
names=[r['name'].upper() for r in roles]+[f'VIDEO {i+1}' for i in range(6)]
notes=np.zeros((826,8),int)
for i in range(8):
    for t,at,length,key,velocity in struct.iter_unpack('<HHHBB',(root/f'build/ten/m{i+2}5').read_bytes()):
        if t==65535:break
        notes[t//4,i]+=1
assert notes.sum()==7965
lut=np.array([((n&15)*17,((n>>4)&15)*17,((n>>8)&15)*17) for n in range(4096)],'u1')
views=[np.memmap(cap/f"{n}.{'meter' if i<10 else 'tile'}",mode='r',dtype=[('us','<u8'),('palette','<u2',16),('fb','u1',(240,160))]) for i,n in enumerate(ids)]
assert all(len(r)>820 for r in views)
for k in [30,66,98,325]:
    draw(k);board.resize((1440,540)).save(base/f'view{k}.png')
if '--preview' not in sys.argv:
    out=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','2560x960','-pix_fmt','rgb24','-r','5','-i','-','-an','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-crf','13','-movflags','+faststart',cap/'display.mp4'],stdin=sp.PIPE)
    for k in range(965):
        draw(k)
        out.stdin.write(board.tobytes())
    out.stdin.close()
    assert out.wait()==0
