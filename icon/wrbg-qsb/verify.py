"""Compare lead pitch energy and released shots with the encoded emulator output."""
import json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
b=Path('build')
def ff(*args):
    return subprocess.check_output(['ffmpeg','-v','error','-y',*map(str,args)])
score=np.fromfile(b/'score','u1')
audio=np.fromfile(b/'speaker.f32','<f4')
sr=22050
first=np.flatnonzero(score|np.fromfile(b/'bass','u1')|np.fromfile(b/'harmony','u1'))[0]
offset=np.flatnonzero(abs(audio)>.002)[0]/sr-first*.05
def fit(pcm,off,scale,start,end):
    ticks=np.arange(start,end,3); ticks=ticks[score[ticks]>0]
    pos=np.rint((off+scale*(ticks*.05+.003))*sr).astype(int)
    win=pcm[pos[:,None]+np.arange(948)]*np.hanning(948)
    spec=np.abs(np.fft.rfft(win,4096))
    hz=440*2**((score[ticks].astype(float)-69)/12)
    amp=spec[np.arange(len(ticks)),np.rint(hz*4096/sr).astype(int)]
    return float(np.mean(amp/(spec[:,60:1200].max(axis=1)+1.e-8)))
scales=np.linspace(.999,1.002,31)
scale=float(scales[np.argmax([fit(audio,offset,s,3400,4200) for s in scales])])
source=np.frombuffer(ff('-i',sys.argv[1],'-vn','-ar',sr,'-ac',1,'-f','f32le','-'),'<f4')
def compare(pcm,off,scale):
    return [round(fit(pcm,off+s,scale,40,4200),3) for s in (0,.75,-.75)]
musical={'master':compare(source,0,1),'guest':compare(audio,offset,scale)}
peak=float(np.abs(audio).max());gain=min(4,.80/peak)
video=b/'Quantize-Something-Blue-ICON2.mp4'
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
report=dict(shots=len(cuts),midpoint_rgb_errors=errors,lead_energy_aligned_plus075_minus075=musical,
    guest=(b/'receipt.txt').read_text(),controls=(b/'controls.txt').read_text(),clock_scale=scale,
    onset_offset=offset,raw_peak=peak,recording_gain=gain,decoded_peak=decoded)
(b/'verification.json').write_text(json.dumps(report,indent=2))
assert decoded<1 and max(errors)<10 and musical['guest'][0]>1.3*max(musical['guest'][1:]),report
