"""Arrange the complete Suno performance for the native Hero DAC band."""
from collections import defaultdict, deque
from pathlib import Path
import json
import re
import sys
import mido

ROOT = Path(__file__).resolve().parent
HERO = ROOT.with_name("wrbg-pipe-hero-band")
sys.path.insert(0, str(HERO))
from arrange import phrase_lead

CHORUSES = [(38.56, 51.30), (72.42, 85.92), (131.98, 147.88)]


def read_notes(path):
    notes, active = [], defaultdict(deque)
    seconds = 0.
    for event in mido.MidiFile(path):
        seconds += event.time
        if event.type not in ("note_on", "note_off"):
            continue
        key = event.channel, event.note
        if event.type == "note_on" and event.velocity:
            active[key].append((seconds, event.velocity))
        elif active[key]:
            start, velocity = active[key].popleft()
            notes.append((start, seconds, event.note, velocity))
    return notes


N = 3304
ALARM = range(2172, 2277)

def grid(notes, role):
    slots = [[] for _ in range(N)]
    for a,b,n,v in notes:
        if b-a < .036 or v < 12:
            continue
        for k in range(max(0,int(a*20)), min(N,int(b*20)+1)):
            overlap = min(b,(k+1)/20)-max(a,k/20)
            if overlap < .017:
                continue
            strength = v + 400*overlap
            if role == "bass":
                strength -= abs(n-39)*1.7
            slots[k].append((strength,n))
    return [max(options, default=(0,0))[1] for options in slots]


def main():
    parts = {p.stem:read_notes(p) for p in (ROOT/"assets").glob("*.mid")}
    # Six independent WAV lanes place MIDI about 0.20 s early. The
    # retained original MP3 is another 0.023 s later than the Suno WAVs.
    parts = {name:[(a+.223,b+.223,n,v) for a,b,n,v in events]
             for name,events in parts.items()}
    grids = {name:grid(notes,"bass" if name=="Bass" else name) for name,notes in parts.items()}
    vocal, synth = grids["Vocals"],grids["Synth"]
    lead = vocal.copy()
    acoustic = json.loads((ROOT/"build/vocal-pitches.json").read_text())
    for k,n in enumerate(acoustic):
        if n and vocal[k] and ((k and acoustic[k-1]==n) or (k+1<N and acoustic[k+1]==n)):
            lead[k] = n
    # Let the sequenced instrumental line answer in sustained vocal gaps.
    start = 0
    while start < N:
        if vocal[start]:
            start += 1
            continue
        end = start+1
        while end<N and not vocal[end]:
            end+=1
        if end-start>=12:
            for k in range(start,end):
                lead[k] = synth[k] or grids["Keyboard"][k]
        start=end
    lead = bytearray(phrase_lead(lead))
    bass, guitar = bytearray(N), bytearray(N)
    for k in range(N):
        n = grids["Bass"][k]
        if n: bass[k] = 36+n%12
        harmony = grids["Backing Vocals"][k] or grids["Guitar"][k]
        if not harmony and (not lead[k] or (k%8 in (4,5))):
            harmony = grids["Keyboard"][k]
        if harmony: guitar[k] = 48+harmony%12
        if k in ALARM:
            lead[k]=bass[k]=guitar[k]=0
    bank=(HERO/"build/kit").read_bytes()[:-N]
    rhythm=bytearray(N)
    events=[]
    for a,b,n,v in parts["Drums"]:
        if n in (35,36): events.append((a,1,3,3,v))
        elif n in (38,40): events.append((a,4,2,2,v))
        elif n in (42,44,46): events.append((a,6,1,1,v))
    for a,b,n,v in parts["Percussion"]:
        if v>=25:
            pitch=(grids["Bass"][min(N-1,round(a*20))] or n)%12
            events.append((a,7+pitch*3,3,4,v))
    hits={}
    for a,index,length,priority,v in events:
        k=round(a*20)
        if k+length<=N and not any(j in ALARM for j in range(k,k+length)):
            hits[k]=max(hits.get(k,(0,0,0,0)),(priority,v,index,length))
    for k,(_,_,index,length) in sorted(hits.items()):
        rhythm[k:k+length]=bytes(range(index,index+length))
    for name,data in [('score',lead),('bass',bass),('harmony',guitar),('kit',bank+rhythm)]:
        (ROOT/"build"/name).write_bytes(data)
    # Fill the three missing entries in the native player's sparse oscillator tables.
    # Both tables must match the linked source exactly before replacement.
    import struct
    exe=(HERO/"build/pipe").read_bytes()
    for header,array,convert in [('score.h','pitch_hz',lambda f:round(f)),
                                ('synth.h','step_hz',lambda f:round(65536*f/12500))]:
        src=(HERO/'build'/header).read_text()
        pat=array+r'\[[^\]]*\] = \{([^}]+)\}'
        old=list(map(int,re.search(pat,src)[1].split(',')))
        new=old.copy()
        for n in range(36,84):
            if not new[n]: new[n]=convert(440*2**((n-69)/12))
        fmt='<'+str(len(old))+'H'
        before=struct.pack(fmt,*old)
        assert exe.count(before)==(2 if array=="pitch_hz" else 1), array
        exe=exe.replace(before,struct.pack(fmt,*new))
        (ROOT/'build'/header).write_text(re.sub(pat,lambda m:m[0].replace(m[1],','.join(map(str,new))),src))
    (ROOT/'build/pipe').write_bytes(exe)
    stats={}
    for a,b in [(0,N/20),*CHORUSES]:
        span=range(round(a*20),round(b*20))
        voiced=[k for k in span if vocal[k] and k not in ALARM]
        old=(HERO/'build/score').read_bytes()
        stats[str(a)]=dict(voiced=len(voiced),old_matches=sum(bool(old[k]) and old[k]%12==vocal[k]%12 for k in voiced),
                           new_matches=sum(bool(lead[k]) and lead[k]%12==vocal[k]%12 for k in voiced))
    (ROOT/'build/match.json').write_text(json.dumps(stats,indent=2))
    print(stats)
if __name__=='__main__': main()
