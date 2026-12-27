"""Editorial syslog view from emulator counters, snapshots and guest receipts."""
import json, subprocess as sp,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'train'))
sys.argv+=['--lab','--groove']
from take import ids,cap,single
from edition import out as base,title as marquee,synth
font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',21)
bold=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',23,index=1)
net=np.array([[int(k) for k in row.split()[:2]] for row in (cap/'network').read_text().splitlines()])
assert len(net)==2535 and np.all(net[:,0]==np.arange(len(net)))
clock=np.loadtxt(marquee/'stage/build/clock')
meta=json.loads((cap/'mix.json').read_text())
receipts=(cap/'receipt.txt').read_text().splitlines()
summary=next(s for s in receipts if s.startswith('TOP '))
assert summary=='TOP reports=415 reads=8260 error=0'
views=[np.memmap(cap/f'{n}.{"tile" if i<16 else "unit"}',mode='r',dtype=single) for i,n in enumerate(ids) if i>=10]
tracks=[np.fromfile(cap/f'{n}.f32','<f4')[:845*4410].reshape(-1,4410) for n in ids[:10]]
vol=np.array([np.sqrt(np.mean((x*r['gain'])**2,axis=1)) for x,r in zip(tracks,meta['roles'])])
history=[]
def event(f,src,msg):
    line=f'{f//300:02}:{f//5%60:02}.{f%5*2}  {src:<10} {msg}'
    history.append(line)
    print(line)
def shot(f,name,msg):
    ts,count,*_=(cap/name/'stats').read_text().split()
    event(f,'BOOT',f'{float(ts):6.1f}s  {msg:<27} {count:>6} packets')
aqua='#56f5d7'; gold='#ffcd68';light='#ecf6ff';blue='#8ab5e8'
cmd=['ffmpeg','-v','error','-y','-i',base/'Five-Bit.mp4','-f','rawvideo','-pix_fmt','rgb24','-s','1920x360','-r','5','-i','-','-filter_complex','[0:v]scale=1920:720[v];[v][1:v]vstack=inputs=2:shortest=1[all]','-map','[all]','-map','0:a','-c:a','copy','-c:v','libx264','-preset','veryfast','-crf','13','-pix_fmt','yuv420p','-movflags','+faststart',base/'Five-Bit-Syslog.mp4']
with sp.Popen(cmd,stdin=sp.PIPE) as enc:
 for f in range(965):
    img=Image.new('RGB',(1920,360),'#091525')
    d=ImageDraw.Draw(img)
    def line(x,y,s,c=light,face=font):d.text((x,y),s,font=face,fill=c)
    d.rectangle((0,0,1920,3),fill=aqua)
    line(30,17,'5-BIT ICON  /  SYSLOG     +     RECONSTRUCTED FROM CAPTURES',aqua,bold)
    d.line((1010,22,1010,336),fill='#375978',width=2)
    if f<60:
        if f==0:shot(f,'server','LEXICON console')
        if f<=30:
            for k in range(max(0,f*2-1),min(31,f*2+1)):shot(f,f'boot{k}-0',f'ICON2 {ids[k]:02} boot screen')
        if f==31:shot(f,'login','login capture')
        if f==39:shot(f,'stty','terminal setup')
        if f==51:shot(f,'command','shell command capture')
        line(1050,17,'01  /  NETWORK BOOT    •    CONDENSED',gold,bold)
        for i,n in enumerate(ids):
            x=1050+(i%8)*104;y=75+i//8*61
            line(x,y,f'{n:02}',aqua if i<=2*f else blue,bold)
            if i<=2*f:d.rectangle((x,y+35,x+72,y+41),fill=aqua)
    elif f<120:
        k=f-60
        if k==0:event(f,'TITLE','Separate guest take  /  31 ICON2 + LEXICON')
        if k%5==0:
            row=clock[int(np.load(marquee/'indices.npy')[k])]
            event(f,'MARQUEE',f'frame {k:02}   +{row[1]:5.2f}s    {int(row[2])} packets   mode {int(row[3])}')
        line(1050,17,'02  /  THIRTY-TWO NATIVE VIEWPORTS',gold,bold)
        for n in range(32):
            x=1050+n%8*104;y=75+n//8*61
            line(x,y,f'{n:05b}',gold if n==3 else aqua)
        line(1050,315,'00011 = LEXICON    /    address by screen position',blue)
    else:
        k=f-120
        if k==0:event(f,'PLAY','Full ensemble take  /  common recording clock')
        if k==4:event(f,'DAC',f"16 starts   spread {max(meta['first_us'])-min(meta['first_us'])} us")
        if k%5==0 and k>0:
            packets=net[k*3-1,1]
            delta=packets-net[max(0,k*3-16),1]
            flips=sum(np.searchsorted(x['us'],k*200000,'right') for x in views)
            event(f,'ARCNET',f'{packets:6} packets   +{delta:3}   {flips:5} stage + plant flips')
        line(1050,17,'03  /  NATIVE SYNTHESIS    •    RMS' if synth else '03  /  RECORDED CHANNEL LEVELS    •    RMS',gold,bold)
        for i,r in enumerate(meta['roles']):
            x=1050+i//5*425;y=69+i%5*55
            line(x,y,f"{r['node']}  {r['name'].upper()}",light)
            d.rectangle((x,y+30,x+373,y+38),fill='#203b57')
            w=int(374*np.clip((20*np.log10(vol[i,k]+1e-7)+60)/60,0,1))
            if w:d.rectangle((x,y+30,x+w,y+38),fill=gold if i<2 else aqua)
    # Keep late disk receipts out of the chronological event stream.
    final=f>=950
    for i,msg in enumerate(history[-(5 if final else 9):]):
        line(30,65+i*31,msg,aqua if msg==history[-1] else blue if i<3 else light)
    if final:
        d.rectangle((26,228,978,340),fill='#18324b')
        line(42,237,'POST-RUN SUMMARY   /   AFTER DISK FLUSH',gold,bold)
        line(42,271,summary)
        line(42,303,'10 players / 6 scenes / 15 receivers / 1 server',aqua)
    enc.stdin.write(img.tobytes())
 enc.stdin.close()
 assert enc.wait()==0
print('\nPOST-RUN SUMMARY / AFTER DISK FLUSH')
print(summary)
