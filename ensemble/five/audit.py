from pathlib import Path
import numpy as np
from PIL import Image
import sys
base=Path(__file__).resolve().parents[1]/'build/five'
pilot='--pilot' in sys.argv;stage=base/('pilot' if pilot else 'stage')/'build'
def board(row):
    return row.reshape(4,8,60,80,3).transpose(0,2,1,3,4).reshape(240,640,3)
slots=[8,16,9,17,13,21,14,22,15,23,10,11,12,18,19,20,25,26,27,28,29,0,1,5,6,7,2,4,24,30,31,3]
art=np.fromfile(base/('art1.raw' if pilot else 'art.raw'),'u1').reshape(60,32,60,80)
pal=np.array([0x2100,0x5320,0x8530,0xCB70,0xFED0,0xFFFF,0xAD20,0x9F60,0x3590,0x36F0,0x4AF0,0x7EF0,0xC5F0,0xF790,0xF640,0x4210])
lut=np.stack([(pal>>s & 15)*17 for s in (4,8,12)],axis=1).astype('u1')
if '--design' in sys.argv:
    Image.fromarray(board(lut[art[32]])).save(base/'design.png')
    sys.exit()
data=np.fromfile(stage/'title.rgb','u1').reshape(-1,32,60,80,3)[:,np.argsort(slots)]
expected=lut[art]
inks=np.array([0,0,1,1,3,3,1,1,2,2,2,2,1,1,2,0])
expected[:,3]=np.array([[0,0,0],[0,255,255],[255,255,0],[255,255,255]])[inks[art[:,3]]]
for offset in range(5):
    idx=np.arange(60)*4+offset
    diff=np.count_nonzero(data[idx]!=expected,axis=(2,3,4))
    print(offset,(diff==0).sum(),diff.max(),np.nonzero(diff.sum(axis=0))[0])
    if not np.any(diff):break
assert not diff.any(),np.argsort(diff.sum(axis=0))[-4:]
assert all(np.any(np.diff(data[idx,n],axis=0)) for n in range(32))
if not pilot:
    np.save(base/'indices.npy',idx)
    np.save(base/'title.npy',np.stack([board(row) for row in data[idx]]))
    for i in (6,31,49):
        Image.fromarray(board(data[idx[i]])).save(base/f'proof{i}.png')
