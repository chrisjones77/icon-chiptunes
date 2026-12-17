"""Read the guest bitmap clock from each captured frame using its own font."""
import json,re,subprocess
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
old=root.with_name('wrbg-pipe-robot')
font=(old/'qnx/font.h').read_text()
keys=re.search(r'glyph_keys\[\]="([^"]+)',font)[1]
rows=re.findall(r'\{(\d+(?:,\d+){6})\}',font)
letters={k:((np.array(list(map(int,r.split(','))))[:,None]>>np.arange(4,-1,-1))&1) for k,r in zip(keys,rows)}
templates=[]
for s in range(166):
    digits=f'{s//60}:{s%60:02d}'
    templates.append(np.hstack([np.pad(letters[c],((0,0),(0,1))) for c in digits]))
templates=np.array(templates)
clip=next((old/'dist').glob('*.mp4'))
data=subprocess.check_output(['ffmpeg','-v','error','-i',str(clip),'-vf','crop=48:14:468:370,scale=24:7:flags=neighbor','-pix_fmt','gray','-f','rawvideo','-'])
frames=np.frombuffer(data,'u1').reshape(-1,7,24)>150
levels=np.array([np.count_nonzero(templates!=f,axis=(1,2)) for f in frames])
clock=levels.argmin(axis=1);valid=levels.min(axis=1)==0
sig=json.loads((old/'build/signal.json').read_text())
time=(np.arange(len(clock))/15-sig['new_offset'])/sig['scale']
use=valid&(time>0)&(time<165)
lag=np.floor(time[use])-clock[use]
out=dict(readable=int(use.sum()),eligible=int(((time>0)&(time<165)).sum()),median_lag=float(np.median(lag)),p95_lag=float(np.percentile(lag,95)),max_lag=float(lag.max()),distinct_seconds=len(np.unique(clock[use])))
print(out)
(root/'build/clock.json').write_text(json.dumps(out))
