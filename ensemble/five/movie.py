"""Native screen montage. The syslog is rendered separately."""
import sys,subprocess as sp
from pathlib import Path
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'lab'))
sys.argv.append('--groove')
import opening as o
from edition import out,music,title as marquee
title=np.load(marquee/'title.npy')
assert title.shape==(60,240,640,3)
with sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-s','2560x960','-pix_fmt','rgb24','-r','5','-i','-','-an','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-crf','11','-movflags','+faststart',out/'display.mp4'],stdin=sp.PIPE) as enc:
    for f in range(965):
        if f<60:o.boot(f*2)
        elif f<120:
            enc.stdin.write(Image.fromarray(title[f-60]).resize((2560,960),0).tobytes())
            continue
        else:o.begin(f-120)
        enc.stdin.write(o.board.tobytes())
    enc.stdin.close()
    assert enc.wait()==0
sp.run(['ffmpeg','-v','error','-y','-i',out/'display.mp4','-i',music,'-vf','drawgrid=w=320:h=240:t=3:color=0x01070f,drawbox=x=0:y=0:w=iw:h=ih:t=3:color=0x01070f','-c:v','libx264','-crf','13','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart','-c:a','aac','-ar','44100','-b:a','192k',out/'Five-Bit.mp4'],check=True)
