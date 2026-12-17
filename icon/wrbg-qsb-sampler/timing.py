from pathlib import Path
import numpy as np
from scipy.signal import correlate,butter,sosfilt
def timing(audio):
 rate=22050
 ref=np.fromfile('build/reference.pcm','<i2').astype(float)
 pairs=[]
 lp=butter(3,1800,fs=rate,output="sos")
 for sec in range(1,min(216,int(len(audio)/rate)-2),2):
    idx=round(sec*rate)
    x=audio[idx:idx+rate*2].astype(float)
    y=np.interp((sec+np.arange(rate//2)/rate/1.0006)*12500,np.arange(sec*12500,(sec+1)*12500),ref[sec*12500:(sec+1)*12500])
    if np.std(y)<10:continue
    # Match timing below 1.8 kHz to reduce sensitivity to DAC sample holds.
    x,y=sosfilt(lp,x),sosfilt(lp,y)
    c=correlate(x,y,'valid')
    power=np.r_[0,np.cumsum(x*x)]
    c/=np.sqrt(np.maximum(power[-1]*1.e-7,power[len(y):]-power[:-len(y)])*sum(y*y))
    j=np.argmax(c)
    pairs.append((sec,sec+j/rate,float(c[j])))
 a=np.array(pairs)
 print(a[:4],a[-3:])
 scale,offset=np.polyfit(a[:,0],a[:,1],1)
 residual=abs(a[:,1]-offset-scale*a[:,0])
 print('scale offset max residual min/median correlation',scale,offset,max(residual),min(a[:,2]),np.median(a[:,2]))
 return float(scale),float(offset),float(max(residual)),pairs
if __name__=='__main__':timing(np.fromfile('build/speaker.f32','<f4'))
