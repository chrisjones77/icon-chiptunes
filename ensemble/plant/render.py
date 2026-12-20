"""Record all sixteen native screens, then render the separate audio illustration."""
import sys,subprocess as sp,json
from pathlib import Path
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'wall'))
sys.argv.append('--native')
import export as wall
base=wall.wall=root/'build/plant'
cap=wall.cap=wall.band.cap=base/'stage/build/capture'
ff=['ffmpeg','-v','error','-y']
def levels():
    volume=[]
    for role in wall.band.roles:
        x=np.fromfile(cap/f"{role['node']}.f32",'<f4')
        assert len(x)>=169*22050-10
        x=np.pad(x,(0,max(0,169*22050-len(x))))[:169*22050]
        rms=np.sqrt((x.reshape(1690,2205)**2).mean(axis=1))
        gain=np.percentile(rms[rms>rms.max()*.005],97)
        z=np.clip((rms/gain)**.52,0,1)
        for n in range(1,len(z)): z[n]=max(z[n],z[n-1]*.83)
        volume.append(z)
    (base/'levels.json').write_text(json.dumps(np.stack(volume,axis=1).astype(float).round(3).tolist()))
def plates(tiles):
    meters=[np.fromfile(cap/f"{r['node']}.meter",dtype=tiles[0].dtype) for r in wall.band.roles]
    for r in meters:
        assert len(r)>820 and len(np.unique(r['fb'][:,54:110,65:116],axis=0))>3
    views=tiles+meters
    positions=[(288+(i%3)*448,(i//3)*378,448,378) for i in range(6)]+[(1632*(i%2),216*(i//2),288,216) for i in range(10)]
    out=sp.Popen(ff+['-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-r','20','-i','-','-an','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',cap/'display.mp4'],stdin=sp.PIPE)
    lut=np.array([((n&15)*17,((n>>4)&15)*17,((n>>8)&15)*17) for n in range(4096)],'u1')
    board=Image.new('RGB',(1920,1080),'#030913')
    last=[-1]*16
    for t in range(3380):
        dirty=False
        for i,r in enumerate(views):
            j=max(0,int(np.searchsorted(r['us'],50000*t,side='right'))-1)
            if j==last[i]:continue
            dirty=True
            last[i]=j
            x,y,w,h=positions[i]
            page=r[j]['fb']
            idx=np.stack((page&15,page>>4),axis=2).reshape((240,320))
            palette=lut[r[j]['palette']>>4]
            board.paste(Image.fromarray(palette[idx]).resize((w,h),0),(x,y))
        if dirty:pixels=board.tobytes()
        out.stdin.write(pixels)
    out.stdin.close()
    assert out.wait()==0
def customize(s):
    start=s.index("const panels=")
    end=s.index("async function load()",start)
    code=(here/'train.js').read_text()+'\nconst levels='+(base/'levels.json').read_text()+';\n'+(here/'ui.js').read_text()
    s=s[:start]+code+s[end:]
    s=s.replace('</style>',(here/'ui.css').read_text()+'</style>')
    s=s.replace('</video>', '</video><canvas id="train" width="1344" height="324"></canvas><div id="zones"></div>')
    s=s.replace('VIDEO &nbsp; 3 × 2','PLANT VIEW').replace('Whole wall','All displays')
    return s.replace('Six ICON2s draw the plant live in QNX from the score. Click a display to enlarge it, then click again to return.', 'Click any of the 16 ICON2 screens to enlarge it. The side instruments show each player before mixing. The treatment train follows your mix. Click a stage to isolate its pair, then click again to restore all tracks.')
if __name__=='__main__':
    if '--console' not in sys.argv:
        first,tiles=wall.verify()
        levels()
        wall.band.audio(first)
        plates(tiles)
    wall.console(customize,'Pipe-Plant.html')
