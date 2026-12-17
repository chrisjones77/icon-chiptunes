"""Align both emulator captures to the spoken alarm and export chorus auditions."""
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate, resample_poly

ROOT=Path(__file__).resolve().parent
RATE=22050
CHORUSES=((38.56,51.30),(72.42,85.92),(131.98,147.88))

def read_take(root):
    audio=np.fromfile(root/"build/speaker.f32","<f4")
    banks=b"".join((root/f"build/voice{k}").read_bytes() for k in (1,2))
    alarm=resample_poly(np.frombuffer(banks,"<i2").astype(float),441,250)
    search=audio[106*RATE:117*RATE]
    coarse=int(correlate(search,alarm,"valid",method="fft").argmax())
    offsets=[]
    quality=[]
    for t in (.2,.6,1.,1.4,1.8,2.2,2.6,3.):
        j=round(t*RATE)
        template=alarm[j:j+round(.18*RATE)]
        if max(abs(template))<100: continue
        start=coarse+j-round(.018*RATE)
        window=search[start:start+len(template)+round(.036*RATE)]
        corr=correlate(window,template,"valid")
        power=correlate(window**2,np.ones(len(template)),"valid")
        scores=corr/(np.linalg.norm(template)*np.sqrt(np.maximum(power,1e-10)))
        k=int(scores.argmax())
        quality.append(float(scores[k]))
        offsets.append(106+(start+k-j)/RATE)
    assert np.median(quality)>.75 and np.ptp(offsets)<.004
    # The first note and the alarm give two independently observable anchors.
    notes=np.fromfile(root/"build/score","u1")|np.fromfile(root/"build/bass","u1")
    notes |= np.fromfile(root/"build/harmony","u1")
    first_tick=np.flatnonzero(notes)[0]*.05
    first=np.flatnonzero(np.abs(audio)>.003)[0]/RATE
    scale=(np.median(offsets)-first)/(2172*.05-first_tick)
    assert abs(scale-1)<.002
    return audio,first-first_tick*scale,float(np.median(quality)),float(scale)


def check_kit(audio, offset, scale, rhythm, lead, bass, harmony):
    bank=np.frombuffer((ROOT/"build/kit").read_bytes()[:-len(rhythm)],"<i2").reshape(-1,625)
    quiet=(lead==0)&(bass==0)&(harmony==0)
    result={}
    for name,first,last in (("pump",1,3),("rim",4,5),("brush",6,6),("pipe",7,42)):
        ticks=np.flatnonzero(quiet & (rhythm>=first) & (rhythm<=last))
        values=[]
        for tick in ticks:
            sample=resample_poly(bank[rhythm[tick]].astype(float),441,250)[90:810]
            if np.max(np.abs(sample))<70: continue
            onset=round((offset+tick*.05*scale)*RATE)+90
            width=round(.025*RATE)
            window=audio[onset-width:onset+len(sample)+width].astype(float)
            if len(window)<len(sample): continue
            power=np.convolve(window**2,np.ones(len(sample)),"valid")
            scores=correlate(window,sample,"valid")/(np.linalg.norm(sample)*np.sqrt(power+1e-10))
            values.append(float(scores.max()))
        assert values and np.median(values)>.55,(name,values)
        result[name]={"isolated_windows":len(values),"median_correlation":round(float(np.median(values)),3)}
    return result

def main():
    out=ROOT/"dist/choruses"
    out.mkdir(exist_ok=True)
    old=ROOT.with_name("wrbg-pipe-hero")
    for name in ("score","bass","harmony","synth.h","register-trio.mid"):
        assert (old/"build"/name).read_bytes()==(ROOT/"build"/name).read_bytes(),name
    rhythm=np.fromfile(ROOT/"build/rhythm","u1")
    events=json.loads((ROOT/"build/rhythm.json").read_text())
    pitches=[n for _,n,s in events if s.isdigit()]
    assert pitches and all(24<=n<=35 for n in pitches)
    takes=[read_take(old),read_take(ROOT)]
    lanes=[np.fromfile(ROOT/"build"/f,"u1") for f in ("bass","harmony","score")]
    audio,offset,_,scale=takes[1]
    role_checks={}
    for role,lane,low,high in zip(("bass","guitar","mandolin"),lanes,(36,48,60),(47,59,83)):
        assert np.all((lane==0)|((lane>=low)&(lane<=high)))
        values=[]
        for k in np.flatnonzero(lane):
            if rhythm[k] or sum(part[k]>0 for part in lanes)!=1: continue
            a=round((offset+(k*.05+.007)*scale)*RATE)
            y=audio[a:a+round(.036*RATE)].astype(float)
            t=np.arange(len(y))/RATE
            f=round(65536*440*2**((int(lane[k])-69)/12)/12500)*12500/65536
            waves=[fn(2*np.pi*f*h*t) for h in range(1,6) for fn in (np.cos,np.sin)]
            waves.append(np.ones_like(t))
            matrix=np.column_stack(waves)
            coeff=np.linalg.lstsq(matrix,y,rcond=None)[0]
            residual=y-matrix@coeff
            if np.var(y)>1e-6:
                values.append(1-np.var(residual)/np.var(y))
        assert len(values)>10 and np.median(values)>.90,(role,values[:4])
        role_checks[role]=dict(solo_windows=len(values),median_explained_power=round(float(np.median(values)),4))
    for i,(start,end) in enumerate(CHORUSES,1):
        segments=[]
        for x,o,q,sc in takes:
            excerpt=x[round((start*sc+o)*RATE):round((end*sc+o)*RATE)].copy()
            fade=np.linspace(0,1,round(.008*RATE))
            excerpt[:len(fade)]*=fade
            excerpt[-len(fade):]*=fade[::-1]
            excerpt*=.125/np.sqrt(np.mean(excerpt**2))
            segments.append(excerpt)
        joined=np.concatenate([segments[0],np.zeros(RATE//2),segments[1]])
        assert max(abs(joined))<1
        wavfile.write(out/f"chorus-{i}-trio-then-band.wav",RATE,(32767*joined).round().astype("<i2"))
    checks=check_kit(audio,offset,scale,rhythm,lanes[2],lanes[0],lanes[1])
    report=dict(order=["Hero string trio","Hero full DAC band"],pipe_strikes=len(pitches),
                pipe_midi_range=[min(pitches),max(pitches)],kit_checks=checks,solo_register_checks=role_checks,
                anchors=[dict(offset=o,alarm_match=q,scale=sc) for _,o,q,sc in takes])
    (out/"comparison.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)

if __name__=="__main__":
    main()
