"""Small cue table for the six native scene guests. No picture data."""
from pathlib import Path
from array import array
from math import sqrt
import sys
base=Path(__file__).resolve().parents[1]/'build'
def envelope(i):
    raw=array('h',(base/'ten'/(f'ref{i}.pcm' if i<2 else f'midi{i}.pcm')).read_bytes())
    if sys.byteorder!='little':raw.byteswap()
    assert len(raw)==826*1280
    # RMS per 200 ms picture, normalized within this part.
    levels=[sqrt(sum(v*v for v in raw[x:x+1280])/1280) for x in range(0,len(raw),1280)]
    ref=sorted(levels)[-10]
    return [min(15,round(15*(x/ref)**.7)) for x in levels]
out=base/'groove'
out.mkdir(exist_ok=True)
with (out/'cues.h').open('w') as f:
    f.write('#define GROOVE 1\n'+(base/'lab/cues.h').read_text())
    for name,i,j in [('sing',0,5),('band',6,4),('harmony',1,None)]:
        values=envelope(i) if j is None else [x+16*y for x,y in zip(envelope(i),envelope(j))]
        print('static unsigned char '+name+'[826]={',file=f)
        for a in range(0,826,20):print(','.join(map(str,values[a:a+20]))+',',file=f)
        print('};',file=f)
