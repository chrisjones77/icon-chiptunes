"""Use the first revision's launch sequence and only this take's active displays."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
sys.argv.append('--groove')
import opening as o
import subprocess as sp
from PIL import Image
assert o.cap.parts[-4]=='groove'
with sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-s','2560x960','-pix_fmt','rgb24','-r','5','-i','-','-an','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-crf','11','-movflags','+faststart',o.cap/'display.mp4'],stdin=sp.PIPE) as enc:
    for f in range(965):
        if f<120:o.boot(f)
        else:o.begin(f-120)
        enc.stdin.write(o.board.tobytes())
    enc.stdin.close()
    assert enc.wait()==0
