"""Build three octave-owned parts, then import ChipTune Hero's MIDI into QNX."""
import cmath
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import defaultdict, deque
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

import mido

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"build"
N=3304
ROLES=[("bass",36,47,32),("guitar",48,59,25),("mandolin",60,83,105)]
ALARM=range(2172,2277)

def source():
    path=ROOT/"assets/source.mid"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads((ROOT/"assets/source.json").read_text())["midiSha256"]
    now=0
    active=defaultdict(deque)
    notes=[]
    for m in mido.MidiFile(path):
        now+=m.time
        if m.type not in ("note_on","note_off"): continue
        key=m.channel,m.note
        if m.type=="note_on" and m.velocity: active[key].append((now,m.velocity))
        else:
            t,v=active[key].popleft()
            notes.append((t,now,m.note,m.channel,v))
    return notes

def phrase_lead(original):
    # Dynamic programming penalizes changes in the original melodic interval.
    # Rests release that penalty. Prefer original octave on ties.
    states={}
    runs=[]
    for pitch,items in groupby(original):
        length=sum(1 for _ in items)
        options=[n for n in range(60,84) if n%12==pitch%12] if pitch else [0]
        nxt={}
        for n in options:
            move=abs(n-pitch)/12
            if not states: nxt[n]=(move*length,[])
            else:
                def cost(prev):
                    interval=abs((n-prev)-(pitch-last)) if n and prev else 0
                    collision=40 if n and n==prev and pitch!=last else 0
                    return states[prev][0]+interval*.35+collision
                prev=min(states,key=cost)
                nxt[n]=(cost(prev)+move*length,states[prev][1]+[prev])
        states=nxt; last=pitch; runs.append(length)
    end=min(states,key=lambda k:states[k][0])
    return b"".join(bytes([n])*k for n,k in zip(states[end][1]+[end],runs))

def backing(notes,lead):
    bass=bytearray(N); guitar=bytearray(N)
    lows=[e for e in notes if e[3] in (0,1) and e[1]-e[0]>=.085]
    mids=[e for e in notes if e[3] in (2,3) and e[1]-e[0]>=.075]
    beat=60/147; phase=0.
    for i in range(math.ceil(N*.05/beat)):
        pos=i*beat
        near=[e for e in lows if abs(e[0]-pos)<4]
        if near:
            vector=sum(e[4]*cmath.exp(1j*math.tau*e[0]/beat) for e in near)
            err=(cmath.phase(vector)*beat/math.tau-phase+beat/2)%beat-beat/2
            phase+=max(-.012,min(.012,err))
        for lane,events,offset in ((bass,lows,0),(guitar,mids,beat/2)):
            t=pos+phase+offset; k=round(t*20)
            if k<0 or k>=N or k in ALARM: continue
            picks=[e for e in events if e[0]-.10<=t<=e[1]+.075]
            if not picks: continue
            def rank(e):
                distance=max(0,e[0]-t,t-e[1])
                chord=lead[k] and (lead[k]-e[2])%12 in (3,4,5,7,8,9)
                return (e[4]-350*distance+(14 if lane is guitar and chord else 0),e[1]-e[0])
            e=max(picks,key=rank)
            if lane is bass:
                n=36+e[2]%12; length=min(7,max(5,round((e[1]-t)*20)))
            else:
                n=48+e[2]%12
                length=2 if lead[k] else min(5,max(2,round((e[1]-t)*20)))
            for j in range(k,min(N,k+length)):
                if j not in ALARM: lane[j]=n
    return bytes(bass),bytes(guitar)

def hero_export(hero,parts):
    fixtures=[]; midi=mido.MidiFile(type=1,ticks_per_beat=480)
    for (name,low,high,program),part in zip(ROLES,parts):
        for start in range(0,N,32):
            events=[{"note":n or None,"beats":len(list(items))/8} for n,items in groupby(part[start:start+32])]
            fixture=dict(schema="wrbg-word-fixture",version=1,id="CH-PIPE-SOURCE",word="SOURCE",revision=1,bpm=150,
                         notes=[dict(note=None,beats=sum(x["beats"] for x in events))],
                         candidate=dict(id="CH-PIPE-"+name.upper(),word=name.upper(),notes=events),
                         credit="WRBG The Pipe Says Who, octave-owned arrangement")
            fixtures.append(dict(name=f"{name}-{start}",fixture=fixture,preview=False))
    directory=OUT/"hero"
    manifest=OUT/"hero-fixtures.json"
    manifest.write_text(json.dumps(dict(fixtures=fixtures)))
    subprocess.run(["node",str(ROOT/"render-hero.mjs"),hero,str(manifest),str(directory)],check=True)
    for ch,((name,low,high,program),part) in enumerate(zip(ROLES,parts)):
        tr=midi.add_track(name.title())
        if ch==0: tr.append(mido.MetaMessage("set_tempo",tempo=400000))
        tr.append(mido.Message("program_change",channel=ch,program=program))
        decoded=bytearray()
        for start in range(0,N,32):
            note=0; local=bytearray()
            for msg in mido.MidiFile(directory/f"{name}-{start}.mid").tracks[0]:
                assert msg.time%60==0
                local.extend(bytes([note])*(msg.time//60))
                if msg.type=="note_on": note=msg.note
                if msg.type=="note_off": note=0
            assert not note and local==part[start:start+32]
            decoded.extend(local)
        assert decoded==part and all(n==0 or low<=n<=high for n in decoded)
        (OUT/{"mandolin":"score","guitar":"harmony","bass":"bass"}[name]).write_bytes(decoded)
        delay=0
        for n,g in groupby(decoded):
            dur=60*len(list(g))
            if n:
                tr.append(mido.Message("note_on",channel=ch,note=n,velocity=[68,60,86][ch],time=delay))
                tr.append(mido.Message("note_off",channel=ch,note=n,time=dur))
                delay=0
            else: delay+=dur
        tr.append(mido.MetaMessage("end_of_track",time=delay))
    midi.save(OUT/"register-trio.mid")
    return len(fixtures)

def main():
    OUT.mkdir(exist_ok=True)
    with ZipFile(ROOT/"assets/lead-basis.zip") as z:
        old=z.read("score"); header=z.read("score.h").decode()
    lead=phrase_lead(old)
    assert all(bool(a)==bool(b) and (a-b)%12==0 for a,b in zip(lead,old))
    bass,guitar=backing(source(),lead)
    parts=[bass,guitar,lead]; hero=Path(sys.argv[1]).resolve()
    count=hero_export(str(hero),parts)
    def table(name,values,typ="int"):
        return f"static {typ} {name}[] = {{"+",".join(map(str,values))+"};\n"
    subprocess.run(["node",str(ROOT/"timbres.mjs"),str(hero),str(OUT/"tables.h")],check=True)
    synth=(OUT/"tables.h").read_text()
    pitches=set(bass+guitar+lead)-{0}
    synth+=table("step_hz",[round(65536*440*2**((n-69)/12)/12500) if n in pitches else 0 for n in range(128)],"unsigned")
    (OUT/"synth.h").write_text(synth)
    hz=[round(440*2**((n-69)/12)) if n in pitches else 0 for n in range(128)]
    (OUT/"score.h").write_text(re.sub(r'(pitch_hz\[128\] = )\{[^}]+\}',lambda m:m[1]+"{"+",".join(map(str,hz))+"}",header))
    report=dict(fixtures=count,hero_modules={n:hashlib.sha256((hero/"public/modules"/n).read_bytes()).hexdigest() for n in ("synth.mjs","fixtures.mjs")},
        lead_octave_moved_slots=sum(a!=b for a,b in zip(old,lead)),lead_sounding_slots=sum(bool(n) for n in old),
        voices={role[0]:dict(range=[min(set(p)-{0}),max(p)],attacks=sum(k!=0 for k,g in groupby(p))) for role,p in zip(ROLES,parts)},
        triple_slots=sum(bool(a and b and c) for a,b,c in zip(*parts)))
    (OUT/"registers.json").write_text(json.dumps(report,indent=2)+"\n");print(report)
if __name__=="__main__": main()
