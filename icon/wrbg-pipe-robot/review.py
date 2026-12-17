"""Align actual DAC takes, export hook auditions and check the guest robot signal."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate,resample_poly

ROOT=Path(__file__).resolve().parent
B=ROOT/'build'
OUT=ROOT/'dist'
SUNO=ROOT.with_name('wrbg-pipe-suno')
sys.path.insert(0,str(ROOT.with_name('wrbg-pipe-hero-band')))
from compare import read_take
RATE=22050

def expected_voice():
    codes=np.frombuffer((B/'rframes1').read_bytes()+(B/'rframes2').read_bytes(),'u1').reshape(-1,5)
    waves=np.fromfile(B/'rwaves','i1').reshape(-1,256)
    noise=np.fromfile(B/'rnoise','i1').reshape(-1,256)
    out=[]
    phase=0
    for k,(v,p,g,n,s) in enumerate(codes.astype(int)):
        length=157 if k%4==3 else 156
        x=np.arange(length)
        z=np.zeros(length)
        if g:
            step=round(65536*440*2**((p-69)/12)/12500)
            z+=g*waves[v,((phase+x*step)>>8)%256].astype(float)
            phase=(phase+length*step)%65536
        z+=s*noise[n,(k//4*97+k%4*53+x)%256].astype(float)
        out.append(z)
    pcm=np.concatenate(out)
    titles=np.fromfile(B/'title','i1').astype(float)*118
    pos=0
    for lo,hi in [(952,976),(1638,1663),(2820,2845)]:
        size=(hi-lo)*625
        pcm[lo*625:hi*625]=titles[pos:pos+size]
        pos+=size
    return pcm/32768

def excerpt(take,a,b):
    x,o,_,s=take
    return x[round((o+a*s)*RATE):round((o+b*s)*RATE)].copy()

def main():
    old=read_take(SUNO)
    new=read_take(ROOT)
    ideal=expected_voice()
    original=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(sys.argv[1]),'-ac','1','-ar',str(RATE),'-f','f32le','-']),'<f4')
    all_takes=[(original,0,None,1),old,new]
    gain=[]
    for take in all_takes:
        section=excerpt(take,38.56,51.3)
        gain.append(.105/np.sqrt(np.mean(section**2)))
    gain=np.array(gain)
    gain*=min(1,.92/max(np.max(abs(t[0]))*g for t,g in zip(all_takes,gain)))
    for name,a,b,which in [('title-hook',45.9,49.65,[0,1,2]),('robot-hook',45.9,49.65,[2]),('first-chorus',38.4,51.25,[2]),('second-hook',80.3,85.92,[2]),('final-hook',138.4,143.46,[2])]:
        chunks=[]
        for j in which:
            y=excerpt(all_takes[j],a,b)*gain[j]
            fade=np.linspace(0,1,160)
            y[:160]*=fade
            y[-160:]*=fade[::-1]
            if chunks: chunks.append(np.zeros(RATE//2))
            chunks.append(y)
        wavfile.write(OUT/(name+'.wav'),RATE,(np.concatenate(chunks)*32767).round().astype('<i2'))
    # Compare the guest recording to the independently rendered robotic voice.
    # Small windows allow for the emulated sample clock and DMA start phase.
    correlations=[]
    for a in np.arange(6.5,154,.25):
        y=ideal[round(a*12500):round(a*12500)+625]
        if np.sqrt(np.mean(y*y))<.04: continue
        y=resample_poly(y,441,250)
        x=excerpt(new,a-.05,a+.12).astype(float)
        c=correlate(x,y,'valid')
        den=np.sqrt(np.maximum(1e-12,np.convolve(x*x,np.ones(len(y)),'valid')*np.sum(y*y)))
        correlations.append(float(np.max(c/den)))
    report=dict(old_offset=old[1],new_offset=new[1],scale=new[3],tested_windows=len(correlations),
                median_voice_correlation=float(np.median(correlations)),raw_peak=float(np.max(abs(new[0]))))
    per_call=[]
    for lo,hi in [(952,976),(1638,1663),(2820,2845)]:
        stats=[[],[]]
        for tick in range(lo,hi):
            template=resample_poly(ideal[tick*625:(tick+1)*625],441,250)
            if np.sqrt(np.mean(template**2))<.035: continue
            for values,take in zip(stats,[old,new]):
                audio=excerpt(take,tick*.05-.045,tick*.05+.11).astype(float)
                corr=correlate(audio,template,'valid')
                den=np.sqrt(np.maximum(1e-12,np.convolve(audio**2,np.ones(len(template)),'valid')*np.sum(template**2)))
                values.append(float(max(corr/den)))
        before,after=(float(np.median(v)) for v in stats)
        assert after>.75 and after>before+.25
        per_call.append(dict(source_seconds=lo*.05,windows=len(stats[0]),band=before,robot=after))
    report['title_checks']=per_call
    print(report)
    assert report['median_voice_correlation']>.55
    (B/'signal.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
