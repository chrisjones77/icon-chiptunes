"""Find the first visible frame of each release chapter in the encoded capture."""
import subprocess
import numpy as np

def detect(movie,index,palette,times,chapters,onset,scale):
    width,height=320,180
    # Take every third 15 Hz capture frame. The subgrid still spans the full shot.
    args=['ffmpeg','-v','error','-i',str(movie),'-vf',
          "select=not(mod(n\\,3)),crop=640:360:0:36,scale=320:180:flags=area",
          '-fps_mode','vfr','-an','-pix_fmt','rgb24','-f','rawvideo','-']
    first=[None]*len(chapters)
    observations=[[] for _ in chapters]
    starts=np.array([round(c['start']*20)/20 for c in chapters])
    signatures=palette[index[:,1::4,1::4]]
    proc=subprocess.Popen(args,stdout=subprocess.PIPE)
    i=0
    while True:
        buf=proc.stdout.read(width*height*3)
        if not buf:break
        t=(i*.2-onset)/scale
        i+=1
        cand=np.flatnonzero((times>=t-6)&(times<=t+.35))
        if not len(cand):continue
        pic=np.frombuffer(buf,'u1').reshape(height,width,3)[1::4,1::4]
        errors=np.abs(pic-signatures[cand]).mean(axis=(1,2,3))
        k=int(cand[errors.argmin()])
        scene=int(np.searchsorted(starts,times[k],side='right')-1)
        if errors.min()>5 or scene<0:continue
        ts=i*.2-.2
        if first[scene] is None:first[scene]=round(t,2)
        observations[scene].append((ts,t,times[k],float(errors.min())))
    assert proc.wait()==0 and all(observations)
    return first,observations
