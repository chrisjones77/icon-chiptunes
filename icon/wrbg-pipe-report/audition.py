from pathlib import Path
import json,subprocess,sys
import numpy as np
from scipy.io import wavfile
ROOT=Path(__file__).resolve().parent
OLD=ROOT.with_name('wrbg-pipe-robot')
sys.path.insert(0,str(ROOT.with_name('wrbg-pipe-hero-band')))
from compare import read_take,RATE
windows={'first':(45.9,49.65),'second':(80.3,85.92),'last':(138.4,143.46),
         'intro':(6.30,11.75),'bridge':(98.74,102.08),'outro':(147.88,151.72)}
def main():
    title=sys.argv[1]
    out=ROOT/'build'/title;out.mkdir(exist_ok=True)
    if title=='original':
        p=next((Path.home()/'Documents/WRBG-local-retained/checkout-cleanup-2026-10-06/site-audio').glob('49994749*.mp3'))
        audio=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-ac','1','-ar',str(RATE),'-f','f32le','-']),'<f4')
        offset=0; scale=1
    else:
        audio,offset,_,scale=read_take(OLD if title=='current' else ROOT)
    for name,(a,b) in windows.items():
        y=audio[round((offset+a*scale)*RATE):round((offset+b*scale)*RATE)].copy()
        fade=np.linspace(0,1,150)
        y[:150]*=fade;y[-150:]*=fade[::-1]
        y*=min(.12/np.sqrt(np.mean(y*y)),.94/np.max(abs(y)))
        wavfile.write(out/(name+'.wav'),RATE,(32767*y).round().astype('<i2'))
if __name__=='__main__':main()
