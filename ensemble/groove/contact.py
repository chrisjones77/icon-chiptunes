"""Ordered, native-size detail comparisons for visual review."""
from pathlib import Path
from PIL import Image
import numpy as np, subprocess as sp,sys
root=Path(__file__).resolve().parents[1]
out=root/'build/groove/stage/build/capture'
old=root/'build/lab/stage/build/capture/review'
def sheet(folder,times,slots,where):
    f=folder/'Pipe-Lab.mp4'
    dst=Image.new('RGB',(320*len(slots),240*len(times)))
    select='+'.join('eq(n,'+str(i)+')' for i in times)
    with sp.Popen(['ffmpeg','-v','error','-i',f,'-vf',"select='"+select+"'",'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE) as p:
        for row in range(len(times)):
            frame=Image.frombytes('RGB',(2560,960),p.stdout.read(2560*960*3))
            for col,slot in enumerate(slots):
                x,y=slot%8*320,slot//8*240
                dst.paste(frame.crop((x,y,x+320,y+240)),(col*320,row*240))
        assert p.wait()==0
    dst.save(where)
if __name__=='__main__':
    frames=[325,326,327,328]
    slots=[8,18,19,31]
    if '--before' in sys.argv:sheet(old,frames,slots,out/'before.png')
    else:
        sheet(out,frames,slots,out/'after.png')
        sheet(out,[110,121,150,668,960],[8,11,19,29],out/'story.png')
