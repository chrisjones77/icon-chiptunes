"""Contact sheet from recorded guest pages at the first full second of each chapter."""
import numpy as np
from pathlib import Path
from PIL import Image
base=Path(__file__).resolve().parents[1]/'build/opera'
cap=base/'stage/build/capture'
times=list(map(int,(base/'cues.h').read_text().split('{')[1].split('}')[0].split(',')))
rec=[np.fromfile(cap/f'{n}.tile',dtype=[('us','<u8'),('palette','<u2',16),('fb','u1',(240,160))]) for n in range(26,32)]
sheet=Image.new('RGB',(4*324,6*184),'black')
for k,t in enumerate(times[:-1]+[2825]):
    j=(t+20)//4
    if j>=min(map(len,rec)):continue
    im=Image.new('RGB',(960,480))
    for i,node in enumerate(rec):
        pal=(((node[j]['palette'][:,None]>>np.array([4,8,12]))&15)*17).astype('uint8')
        page=node[j]['fb']
        idx=np.stack([page&15,page>>4],axis=2).reshape(240,320)
        im.paste(Image.fromarray(pal[idx]),((i%3)*320,(i//3)*240))
    sheet.paste(im.resize((320,180),0),(324*(k%4),184*(k//4)))
    if k in (0,7,23):im.resize((960,540),0).save(cap/f'chapter{k+1}.png')
sheet.save(cap/'chapters.png')
