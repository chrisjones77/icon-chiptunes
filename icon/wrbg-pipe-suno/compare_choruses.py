"""Produce level-matched excerpts from the verified recording and both native takes."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent
HERO = ROOT.with_name("wrbg-pipe-hero-band")
sys.path.insert(0, str(HERO))
from compare import read_take, CHORUSES

RATE = 44100
OUT = ROOT/"dist"


def decode(path):
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-ar",str(RATE),
                                   "-ac","2","-f","f32le","-"])
    return np.frombuffer(raw,"<f4").reshape(-1,2)


def loudness(x):
    log = subprocess.run(["ffmpeg","-hide_banner","-nostats","-f","f32le","-ar",str(RATE),
            "-ac","2","-i","-","-af","loudnorm=print_format=json","-f","null","-"],
            input=x.astype("<f4").tobytes(),capture_output=True,check=True).stderr
    return float(re.search(rb'"input_i" : "([^"]+)',log)[1])


def main(original, vocal):
    assert hashlib.sha256(original.read_bytes()).hexdigest()==json.loads((HERO/"assets/source.json").read_text())["sourceSha256"]
    sources = [(decode(original),0,1),(decode(vocal),-.023,1)]
    for root in (HERO, ROOT):
        audio,offset,quality,scale = read_take(root)
        print(root.name,offset,scale,quality)
        audio = np.repeat(resample_poly(audio,2,1)[:,None],2,axis=1)
        sources.append((audio,offset,scale))
    levels=[]
    for audio,offset,scale in sources:
        bars=np.concatenate([audio[round((offset+a*scale)*RATE):round((offset+b*scale)*RATE)] for a,b in CHORUSES])
        levels.append(loudness(bars))
    target=min(-20,min(level-20*np.log10(np.max(abs(x)))-1.5 for level,(x,_,_) in zip(levels,sources)))
    for i,(a,b) in enumerate([*CHORUSES,(45.9,49.65)]):
        chunks=[]
        for level,(x,offset,scale) in zip(levels,sources):
            y=x[round((offset+a*scale)*RATE):round((offset+b*scale)*RATE)].copy()
            fade=np.linspace(0,1,353)[:,None]
            y[:353]*=fade
            y[-353:]*=fade[::-1]
            if chunks: chunks.append(np.zeros((RATE//2,2)))
            chunks.append(y*10**((target-level)/20))
        y=np.concatenate(chunks)
        assert np.max(abs(y))<1
        wavfile.write(OUT/(f"chorus-{i+1}.wav" if i<3 else "title-hook.wav"),RATE,(32767*y).round().astype("<i2"))
    print("Integrated LUFS",levels,"matched to",target)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
