"""Retain the reviewed lead and reduce the source MIDI's two lowest pitch bands."""
import hashlib
import json
import math
from collections import defaultdict, deque
from itertools import groupby
import mido
from band import make_band
from harmony import choose_harmony
from prepare_lead import ROOT, OUT, main as prepare_lead

def arrange():
    prepare_lead()
    path = ROOT / "assets/source.mid"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == json.loads((ROOT / "assets/source.json").read_text())["midiSha256"]
    lead = (OUT / "score").read_bytes()
    slots = [[] for _ in lead]
    active = defaultdict(deque)
    now = 0
    for msg in mido.MidiFile(path):
        now += msg.time
        if msg.type not in ("note_on", "note_off") or msg.channel not in (0, 1):
            continue
        key = (msg.channel, msg.note)
        if msg.type == "note_on" and msg.velocity:
            active[key].append((now, msg.velocity))
            continue
        onset, velocity = active[key].popleft()
        if now-onset < .09:
            continue
        for tick in range(max(0,math.ceil(onset*20-.5)), min(len(lead),math.ceil(now*20-.5))):
            if 2172 <= tick < 2277 or lead[tick] and msg.note > lead[tick]-5:
                continue
            slots[tick].append((msg.note, velocity, now-onset))
    assert not any(active.values())
    bass = bytearray()
    for options in slots:
        # Keep a sounding note through overlaps. Prefer the stronger sustained
        # note when choosing a new bass attack.
        held = bass[-1] if bass else 0
        pick = max(options, key=lambda x: (x[0]==held,x[1],x[2],-x[0]),default=(0,))
        bass.append(pick[0])
    i=0
    for note,group in groupby(bytes(bass)):
        n=sum(1 for _ in group)
        if n==1:
            bass[i]=0
        i+=n
    (OUT/"bass").write_bytes(bass)
    # Copy the reviewed MIDI track verbatim. Give the bass its own channel.
    original = mido.MidiFile(OUT/"lead.mid")
    duet = mido.MidiFile(type=1, ticks_per_beat=original.ticks_per_beat)
    duet.tracks.append(original.tracks[0])
    track = duet.add_track("Original MIDI bass reduction")
    delay = 0
    for note, group in groupby(bass):
        duration = 60 * sum(1 for _ in group)
        if note:
            track.append(mido.Message("note_on", channel=1, note=note, velocity=50, time=delay))
            track.append(mido.Message("note_off", channel=1, note=note, time=duration))
            delay = 0
        else:
            delay += duration
    track.append(mido.MetaMessage("end_of_track", time=delay))
    duet.save(OUT/"duet.mid")
    assert mido.MidiFile(OUT/"duet.mid").tracks[0] == original.tracks[0]
    harmony = choose_harmony(path, lead, bass)
    (OUT/"harmony").write_bytes(harmony)
    track = duet.add_track("Chorus inner harmony")
    delay = 0
    for note, items in groupby(harmony):
        duration = 60*sum(1 for _ in items)
        if note:
            track.append(mido.Message("note_on", channel=2, note=note, velocity=44, time=delay))
            track.append(mido.Message("note_off", channel=2, note=note, time=duration))
            delay = 0
        else:
            delay += duration
    track.append(mido.MetaMessage("end_of_track", time=delay))
    duet.save(OUT/"trio.mid")
    def table(name, values, typ):
        return "static "+typ+" "+name+"[] = {"+",".join(str(n*128 if typ=="int" else n) for n in values)+"};\n"
    sine=[math.sin(math.tau*i/256) for i in range(256)]
    # A rounded, bright lead and a quieter bass with a little second harmonic.
    header=table("lead_wave",[round(89*sine[i]+19*sine[2*i%256]+10*sine[3*i%256]) for i in range(256)],"int")
    header+=table("bass_wave",[round(29*sine[i]+9*sine[2*i%256]+3*sine[3*i%256]) for i in range(256)],"int")
    header+=table("harmony_wave",[round(20*sine[i]+4*sine[3*i%256]) for i in range(256)],"int")
    header+=table("pick_wave",[round(93*sine[i]+24*sine[2*i%256]+14*sine[4*i%256]+9*sine[5*i%256]) for i in range(256)],"int")
    header+=table("step_hz",[round(65536*440*2**((i-69)/12)/12500) if i in set(lead+bass+harmony)-{0} else 0 for i in range(128)],"unsigned")
    (OUT/"synth.h").write_text(header)
    make_band()
    print("Concurrent bass/lead ticks:",sum(bool(l and b) for l,b in zip(lead,bass)))

if __name__=="__main__":
    arrange()
