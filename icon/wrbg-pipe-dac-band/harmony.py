"""Select a quiet inner part from sounding source notes during the choruses."""
import math
from collections import defaultdict, deque
from itertools import groupby

import mido

CHORUSES = ((38.56,51.30), (72.42,85.92), (131.98,147.88))
INTERVALS = {3, 4, 5, 7, 8, 9, 15, 16, 19}

def choose_harmony(path, lead, bass):
    choices = [[] for _ in lead]
    active = defaultdict(deque)
    now = 0.
    for msg in mido.MidiFile(path):
        now += msg.time
        if msg.type not in ("note_on", "note_off") or msg.channel not in (2,3,4):
            continue
        key = (msg.channel, msg.note)
        if msg.type == "note_on" and msg.velocity:
            active[key].append((now, msg.velocity))
            continue
        start, velocity = active[key].popleft()
        # Sample source pitches at the middle of each 50 ms native tick.
        for tick in range(max(0, math.ceil(start*20-.5)), min(len(lead),math.ceil(now*20-.5))):
            if not any(a <= tick/20 and (tick+1)/20 <= b for a,b in CHORUSES):
                continue
            interval = lead[tick] - msg.note
            if interval not in INTERVALS or bass[tick] and msg.note-bass[tick]<5:
                continue
            choices[tick].append((msg.note,interval,velocity))
    assert not any(active.values())
    part = bytearray(len(lead))
    previous = 0
    for i, candidates in enumerate(choices):
        if candidates:
            previous = max(candidates, key=lambda c: (c[0]==previous, c[1] in (3,4,8,9), c[2],-c[1]))[0]
            part[i] = previous
    i = 0
    for pitch, items in groupby(bytes(part)):
        length = sum(1 for _ in items)
        if length < 2:
            part[i:i+length] = bytes(length)
        i += length
    return part
