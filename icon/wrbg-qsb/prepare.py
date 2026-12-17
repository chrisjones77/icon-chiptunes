from pathlib import Path
import sys
import numpy as np
from film import prepare as film
from score import prepare as score
root=Path(__file__).resolve().parent
out=root/'build'
out.mkdir(exist_ok=True)
duration,cuts=film(sys.argv[1],'a9261d6431ba305fc1e50934fc6c109ec51d530cf0a89a204c9edfcbc97384e1',out)
ticks=score(root/'assets/remix.mid',duration,out)
marks=[round(t*20) for t in cuts[::4]]
(out/'score.h').write_text(f'#define SCORE_TICKS {ticks}\n#define CUE_COUNT {len(marks)}\nstatic unsigned cue_tick[]={{'+','.join(map(str,marks))+'};\n')
base=(root/'assets/waves.h').read_text().split('static unsigned step_hz')[0]
step=[0]+[round(440*2**((p-69)/12)*65536/12500) for p in range(1,128)]
(out/'synth.h').write_text(base+'static unsigned step_hz[]={'+','.join(str(min(i,65535))+'U' for i in step)+'};\n')
