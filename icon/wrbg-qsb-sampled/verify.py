"""Compare the disk sample stream and released shots with the encoded emulator output."""
import json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
b=Path('build')
def ff(*args):
    return subprocess.check_output(['ffmpeg','-v','error','-y',*map(str,args)])
score=np.fromfile(b/'score','u1')&127
audio=np.fromfile(b/'speaker.f32','<f4')
sr=22050
from timing import timing
scale,offset,residual,probes=timing(audio)
peak=float(np.abs(audio).max());gain=min(3,.75/peak)
video=b/'QSB-Sampled.mp4'
ff('-i',b/'picture.mp4','-f','f32le','-ar',sr,'-ac',1,'-i',b/'speaker.f32','-c:v','copy','-af',f'volume={gain}','-c:a','aac','-b:a','96k','-shortest','-movflags','+faststart',video)
decoded=float(abs(np.frombuffer(ff('-i',video,'-map','0:a','-f','f32le','-'),'<f4')).max())
refs=np.load(b/'reference.npz')
cuts=refs['times'];pal=refs['palette'];idx=refs['packed'][:,::2,:]>>4
errors=[]
sheet=Image.new('RGB',(640,820),(11,20,29));pen=ImageDraw.Draw(sheet)
pen.text((8,3),'Official Chiptune Cut',fill='white');pen.text((328,3),'Emulated ICON2',fill='white')
for i,(a,z) in enumerate(zip(cuts,[*cuts[1:],len(score)*.05])):
    t=(a+z)/2
    raw=ff('-ss',offset+t*scale,'-i',video,'-frames:v',1,'-vf','crop=640:360:0:36,scale=160:90:flags=area','-pix_fmt','rgb24','-f','rawvideo','-')
    pic=np.frombuffer(raw,'u1').reshape(90,160,3)
    errors.append(round(float(abs(pic-pal[idx[i]]).mean()),2))
    if i in (0,10,25,50):
        y=20+(0,10,25,50).index(i)*200
        ref=ff('-ss',t,'-i',sys.argv[1],'-frames:v',1,'-vf','scale=320:180','-pix_fmt','rgb24','-f','rawvideo','-')
        sheet.paste(Image.frombytes('RGB',(320,180),ref),(0,y))
        sheet.paste(Image.fromarray(pic).resize((320,180),Image.Resampling.NEAREST),(320,y))
        pen.text((4,y+180),f'{t:.1f} s',fill='white')
sheet.save(b/'frames.png')
report=dict(shots=len(cuts),midpoint_rgb_errors=errors,waveform_probes=probes,max_timing_residual=residual,
    guest=(b/'receipt.txt').read_text(),controls=(b/'controls.txt').read_text(),clock_scale=scale,
    onset_offset=offset,raw_peak=peak,recording_gain=gain,decoded_peak=decoded)
(b/'verification.json').write_text(json.dumps(report,indent=2))
assert decoded<1 and max(errors)<10 and residual<.005 and min(p[2] for p in probes)>.7 and 'faults=0' in report['guest'] and 'underruns=0' in report['guest'],report
