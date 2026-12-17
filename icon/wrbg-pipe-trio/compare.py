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
    alarm=np.fromfile(root/"build/alarm","<i2").astype(float)/32768
    alarm=resample_poly(alarm,441,160)
    search=audio[106*RATE:117*RATE]
    matches=correlate(search,alarm,"valid",method="fft")
    k=int(matches.argmax())
    quality=matches[k]/(np.linalg.norm(search[k:k+len(alarm)])*np.linalg.norm(alarm))
    assert quality>.65,(root,quality)
    return audio,106+k/RATE-2172*.05,float(quality)

def voice_levels(chunk,lead,bass,harmony):
    t=np.arange(len(chunk))/RATE
    def hz(note):
        return round(65536*440*2**((int(note)-69)/12)/8000)*8000/65536
    h=hz(harmony)
    others=[hz(lead),3*hz(lead),5*hz(lead),2*h]
    if bass:
        others.extend([hz(bass),2*hz(bass)])
    # In a short analysis window, omit unresolved or coincident partials.
    if any(abs(h-f)<28 for f in others):
        return None
    columns=[fn(2*np.pi*f*t) for f in [h,*others] for fn in (np.cos,np.sin)]
    columns.append(np.ones_like(t))
    coeff=np.linalg.lstsq(np.array(columns).T,chunk,rcond=None)[0]
    return np.hypot(*coeff[:2]),np.hypot(*coeff[2:4])

def main():
    out=ROOT/"dist/choruses"
    out.mkdir(exist_ok=True)
    duet=ROOT.with_name("wrbg-pipe-dac")
    for name in ("score", "bass"):
        assert (ROOT/"build"/name).read_bytes()==(duet/"build"/name).read_bytes()
    takes=[read_take(r) for r in (duet,ROOT)]
    lead=np.fromfile(ROOT/"build/score","u1")
    bass=np.fromfile(ROOT/"build/bass","u1")
    harmony=np.fromfile(ROOT/"build/harmony","u1")
    rows=[]
    for i,(start,end) in enumerate(CHORUSES,1):
        excerpts=[]
        for audio,offset,_ in takes:
            a=round((start+offset)*RATE)
            excerpt=audio[a:a+round((end-start)*RATE)].copy()
            fade=np.linspace(0,1,round(.008*RATE))
            excerpt[:len(fade)]*=fade
            excerpt[-len(fade):]*=fade[::-1]
            # Match whole-excerpt RMS only; keep the internal voice balance.
            excerpt*=.125/np.sqrt(np.mean(excerpt**2))
            excerpts.append(excerpt)
        joined=np.concatenate([excerpts[0],np.zeros(RATE//2),excerpts[1]])
        assert np.max(abs(joined))<1
        wavfile.write(out/f"chorus-{i}-duet-then-trio.wav",RATE,(32767*joined).round().astype("<i2"))
        levels=[]
        active=triple=0
        for tick in range(round(start*20),round(end*20)):
            if not harmony[tick]: continue
            active+=1
            triple+=int(bass[tick]>0)
            results=[]
            for audio,offset,_ in takes:
                a=round((offset+tick*.05+.007)*RATE)
                pair=voice_levels(audio[a:a+round(.036*RATE)],lead[tick],bass[tick],harmony[tick])
                if pair: results.append(pair)
            if results: levels.append(results)
        levels=np.array(levels)
        h,melody=levels[:,1,:].T
        db=20*np.log10(melody/np.maximum(1e-9,h))
        added=20*np.log10(h/np.maximum(1e-9,levels[:,0,0]))
        assert len(h)>10 and np.median(h)>.008 and np.median(added)>10 and np.median(db)>10
        rows.append(dict(chorus=i,source_seconds=[start,end],harmony_slots=active,
                         all_three_slots=triple,resolved_windows=len(h),
                         median_lead_above_harmony_db=round(float(np.median(db)),2),
                         median_harmony_gain_over_duet_at_same_pitch_db=round(float(np.median(added)),2)))
    report=dict(order=["ICON2 DAC duet","ICON2 DAC trio"],slots_ms=50,
                alarm_alignment=[dict(score_offset_s=o,correlation=q) for _,o,q in takes],choruses=rows)
    (out/"comparison.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
