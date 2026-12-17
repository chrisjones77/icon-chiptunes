"""Author the DAC percussion bank and map its hits to the source performance."""
import array
import cmath
import json
import math
import random
import sys
from pathlib import Path

import mido
CHORUSES=((38.56,51.30),(72.42,85.92),(131.98,147.88))

RATE=12500
SLOT=625
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"build"

def make_band():
    now=0
    lows=[]
    mids=[]
    for m in mido.MidiFile(ROOT/"assets/source.mid"):
        now+=m.time
        if m.type=="note_on" and m.velocity:
            if m.channel<2:
                lows.append((now,m.velocity))
            elif 55<=m.note<=66:
                mids.append((now,m.note,m.velocity))
    # Follow a 147 BPM pulse, adjusting the phase locally to bass attacks.
    beat=60/147
    centres=[]
    phase=0
    for i in range(410):
        nominal=i*beat
        region=[(t,v) for t,v in lows if abs(t-nominal)<4]
        z=sum(v*cmath.exp(2j*math.pi*t/beat) for t,v in region)
        if z:
            error=(cmath.phase(z)*beat/math.tau-phase+beat/2)%beat-beat/2
            phase+=max(-.012,min(.012,error))
        centres.append(nominal+phase)
    rng=random.Random(521)
    bank=array.array("h",[0]*SLOT)
    samples={}
    def add(name,length,func):
        start=len(bank)//SLOT
        for i in range(length*SLOT):
            t=i/RATE
            edge=min(1,i/8,(length*SLOT-1-i)/40)
            bank.append(round(edge*func(t)))
        samples[name]=(start,length)
    add("pump",3,lambda t: 4700*math.exp(-29*t)*math.sin(math.tau*(52*t+1.8*(1-math.exp(-45*t)))))
    add("rim",2,lambda t: math.exp(-52*t)*(2300*math.sin(math.tau*379*t)+1900*rng.uniform(-1,1)))
    add("brush",1,lambda t: 1450*math.exp(-85*t)*rng.uniform(-1,1))
    for p in range(24,36):
        f=440*2**((p-69)/12)
        add(str(p),3,lambda t: 2900*math.exp(-20*t)*(math.sin(math.tau*f*t)+.60*math.exp(-17*t)*math.sin(math.tau*2.72*f*t)+.30*math.exp(-30*t)*math.sin(math.tau*4.02*f*t)))
    assert len(bank)*2+3304<65536
    rhythm=bytearray(3304)
    events=[]
    def hit(t,name,note):
        k=round(t*20)
        start,length=samples[name]
        if k<0 or k+length>3304 or (k<2277 and k+length>2172): return
        rhythm[k:k+length]=bytes(range(start,start+length))
        events.append((k,note,name))
    for i,t in enumerate(centres[:-1]):
        chorus=any(a<=t<b for a,b in CHORUSES)
        if t<.3 or t>163.5: continue
        if i%2==0: hit(t,"pump",36)
        elif chorus or i%4==3: hit(t,"rim",37)
        if chorus or (i%4==1 and t>6.44):
            off=(t+centres[i+1])/2
            local=[m for m in mids if abs(m[0]-off)<.07]
            if local and chorus and i%2:
                onset,p,_=max(local,key=lambda m:m[2])
                pipe_note=24+p%12
                hit(onset,str(pipe_note),pipe_note)
            else: hit(off,"brush",42)
    if sys.byteorder!="little": bank.byteswap()
    (OUT/"kit").write_bytes(bank.tobytes()+rhythm)
    (OUT/"rhythm").write_bytes(rhythm)
    (OUT/"kit.h").write_text(f"#define KIT_BYTES {len(bank)*2}U\n")
    (OUT/"rhythm.json").write_text(json.dumps(events)+"\n")
    midi=mido.MidiFile(OUT/"register-trio.mid")
    for channel,title,selected in [(9,"Pump, rim and brush",[(k,n) for k,n,s in events if not s.isdigit()]),(3,"Pitched pipe strikes",[(k,n) for k,n,s in events if s.isdigit()])]:
        tr=midi.add_track(title)
        prev=0
        for k,n in sorted(selected):
            tr.append(mido.Message("note_on",channel=channel,note=n,velocity=60,time=k*60-prev))
            name=str(n) if channel==3 else {36:"pump",37:"rim",42:"brush"}[n]
            first,length=samples[name]
            assert rhythm[k]==first
            held=1
            while held<length and rhythm[k+held]==first+held:
                held+=1
            tr.append(mido.Message("note_off",channel=channel,note=n,time=held*60))
            prev=(k+held)*60
    midi.save(OUT/"hero-band.mid")

if __name__=="__main__":
    make_band()
