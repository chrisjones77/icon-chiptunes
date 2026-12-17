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
    if root==ROOT:
        banks=b"".join((root/f"build/voice{k}").read_bytes() for k in (1,2))
        alarm=resample_poly(np.frombuffer(banks,"<i2").astype(float),441,250)
    else:
        alarm=resample_poly(np.fromfile(root/"build/alarm","<i2").astype(float),441,160)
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
    first_tick=np.flatnonzero(notes)[0]*.05
    first=np.flatnonzero(np.abs(audio)>.003)[0]/RATE
    scale=(np.median(offsets)-first)/(2172*.05-first_tick)
    assert abs(scale-1)<.002
    return audio,first-first_tick*scale,float(np.median(quality)),float(scale)

def voice_levels(chunk,lead,bass,harmony,rate):
    t=np.arange(len(chunk))/RATE
    def hz(note):
        return round(65536*440*2**((int(note)-69)/12)/rate)*rate/65536
    h=hz(harmony)
    others=[hz(lead),3*hz(lead),5*hz(lead),2*h]
    if rate==12500:
        others.extend([2*hz(lead),4*hz(lead),3*h])
        if abs(hz(lead)-3*h)<28: return None
    if bass:
        others.extend([hz(bass),2*hz(bass)])
    # In a short analysis window, omit unresolved or coincident partials.
    if any(abs(h-f)<28 for f in others):
        return None
    columns=[fn(2*np.pi*f*t) for f in [h,*others] for fn in (np.cos,np.sin)]
    columns.append(np.ones_like(t))
    coeff=np.linalg.lstsq(np.array(columns).T,chunk,rcond=None)[0]
    return np.hypot(*coeff[:2]),np.hypot(*coeff[2:4])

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
    duet=ROOT.with_name("wrbg-pipe-trio")
    for name in ("score", "bass", "harmony"):
        assert (ROOT/"build"/name).read_bytes()==(duet/"build"/name).read_bytes()
    takes=[read_take(r) for r in (duet,ROOT)]
    lead=np.fromfile(ROOT/"build/score","u1")
    bass=np.fromfile(ROOT/"build/bass","u1")
    rhythm=np.fromfile(ROOT/"build/rhythm","u1")
    harmony=np.fromfile(ROOT/"build/harmony","u1")
    rows=[]
    for i,(start,end) in enumerate(CHORUSES,1):
        excerpts=[]
        for audio,offset,_,scale in takes:
            a=round((start*scale+offset)*RATE)
            excerpt=audio[a:a+round((end-start)*scale*RATE)].copy()
            fade=np.linspace(0,1,round(.008*RATE))
            excerpt[:len(fade)]*=fade
            excerpt[-len(fade):]*=fade[::-1]
            # Match whole-excerpt RMS only; keep the internal voice balance.
            excerpt*=.125/np.sqrt(np.mean(excerpt**2))
            excerpts.append(excerpt)
        joined=np.concatenate([excerpts[0],np.zeros(RATE//2),excerpts[1]])
        assert np.max(abs(joined))<1
        wavfile.write(out/f"chorus-{i}-trio-then-band.wav",RATE,(32767*joined).round().astype("<i2"))
        levels=[]
        active=triple=0
        for tick in range(round(start*20),round(end*20)):
            if not harmony[tick]: continue
            active+=1
            triple+=int(bass[tick]>0)
            results=[]
            for (audio,offset,_,scale),rate in zip(takes,(8000,12500)):
                a=round((offset+tick*.05*scale+.007)*RATE)
                pair=voice_levels(audio[a:a+round(.036*RATE)],lead[tick],bass[tick],harmony[tick],rate)
                if pair: results.append(pair)
            if len(results)==2: levels.append(results)
        levels=np.array(levels)
        h,melody=levels[:,1,:].T
        db=20*np.log10(melody/np.maximum(1e-9,h))

        assert len(h)>10 and np.median(h)>.008 and np.median(db)>10
        rows.append(dict(chorus=i,source_seconds=[start,end],harmony_slots=active,
                         all_three_slots=triple,resolved_windows=len(h),
                         median_lead_above_harmony_db=round(float(np.median(db)),2),
                         percussion_slots=int(np.count_nonzero(rhythm[round(start*20):round(end*20)]))))
    checks=check_kit(takes[1][0],takes[1][1],takes[1][3],rhythm,lead,bass,harmony)
    report=dict(kit_checks=checks,order=["ICON2 DAC trio","12.5 kHz DAC band"],slots_ms=50,
                alarm_alignment=[dict(score_offset_s=o,median_alarm_window_correlation=q,capture_seconds_per_score_second=s) for _,o,q,s in takes],choruses=rows)
    (out/"comparison.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
