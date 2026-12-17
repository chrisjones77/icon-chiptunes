"""Resynthesize the title's four syllables on MIDI pitch, with sharper transients."""
import subprocess
import numpy as np
import pyworld as pw
from scipy.signal import resample_poly
from scipy.io import wavfile
from voice import OUT,SRC,TIME,melody

# Slot-aligned boundaries retain the drawn-out and repeated final vowel in the main voice.
REGIONS=[(952,976),(1638,1663),(2820,2845)]
def main():
    path=OUT/'diction/question.aiff'
    path.parent.mkdir(exist_ok=True)
    subprocess.run(['say','-v','Samantha','-r','165','-o',str(path),'The pipe says who?'],check=True)
    rate=24000
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ar',str(rate),'-ac','1','-f','f64le','-'])
    speech=np.frombuffer(raw,'<f8').copy()
    active=np.flatnonzero(abs(speech)>.002)
    speech=np.pad(speech[active[0]:active[-1]+1],(300,300))
    f,ts=pw.dio(speech,rate,frame_period=5)
    f=pw.stonemask(speech,f,ts,rate)
    sp=pw.cheaptrick(speech,f,ts,rate)
    ap=pw.d4c(speech,f,ts,rate)
    pitch,_=melody()
    samples=[]
    for k,(lo,hi) in enumerate(REGIONS):
        length=(hi-lo)*625
        duration=length/12500
        # Preserve consonant transitions from one continuously pronounced question.
        indices=np.rint(np.linspace(0,len(ts)-1,round(duration/.005))).astype(int)
        times=lo*.05+np.arange(len(indices))*.005
        midi=pitch[np.clip((times*80).astype(int),0,len(TIME)-1)]
        hz=440*2.**((midi-69)/12)
        hz[f[indices]==0]=0
        y=pw.synthesize(hz,sp[indices].copy(),ap[indices].copy(),rate,frame_period=5)
        y=resample_poly(y,25,48)[:length]
        y=np.pad(y,(0,length-len(y)))
        y=np.tanh(1.2*y/(np.quantile(abs(y),.99)+1e-10))
        fade=np.linspace(0,1,63)
        y[:63]*=fade;y[-63:]*=fade[::-1]
        samples.append(np.rint(117*y).astype('i1'))
        wavfile.write(OUT/f'title-{k+1}.wav',12500,(y*22000).astype('<i2'))
    (OUT/'title').write_bytes(b''.join(x.tobytes() for x in samples))
if __name__=='__main__':main()
