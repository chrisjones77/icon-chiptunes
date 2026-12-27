"""Only MIDI, stage chapter metadata and oscillator code enter this build."""
import json,struct,subprocess as sp,shutil
from pathlib import Path
from collections import defaultdict,deque
import numpy as np,mido
root=Path(__file__).resolve().parents[1]
out=root/'build/synth'
out.mkdir(parents=True,exist_ok=True)
names=['Vocals','Backing Vocals','Synth','Keyboard','Brass','Bass','Drums','Percussion','Guitar','FX']
nodes=[24,16,17,18,19,20,21,22,23,25]
rate=6400
freq=[round(65536*440*2**((k-69)/12)/rate) if k<96 else 0 for k in range(128)]
(out/'pitch.h').write_text('static unsigned pitch[]={\n'+',\n'.join(','.join(map(str,freq[i:i+12])) for i in range(0,128,12))+'};\n')
sp.run(['cc','-std=gnu89','-O2','-Wno-return-type','-Wno-deprecated-non-prototype','-I',out,root/'synth/ref.c','-o',out/'ref'],check=True)
meta=[];levels=[];hits=bytearray(3304)
for i,name in enumerate(names):
    notes=[];at=0;held=defaultdict(deque)
    for e in mido.MidiFile(root.parent/'icon/wrbg-pipe-suno/assets'/(name+'.mid')):
        at+=e.time
        if e.type not in ('note_on','note_off'):continue
        q=held[e.channel,e.note]
        if e.type=='note_on' and e.velocity:q.append((at,e.velocity))
        elif q:
            t,v=q.popleft()
            a=round((t+.2)*rate)
            n=1120 if i in (6,7) else max(100,round((at-t)*rate))
            assert a<3304*320 and n<32768 and 0<freq[e.note]<32000
            notes.append((a,n,e.note,v))
            if i>=2:hits[a//320]|=1<<(i-2)
    assert not any(held.values()) and 0<len(notes)<3072
    scale=1.
    for _ in range(5):
        data=b''.join(struct.pack('<HHHBB',a//320,a%320,n,key,min(127,max(1,round(v*scale)))) for a,n,key,v in sorted(notes))+b'\xff'*8
        result=sp.run([out/'ref',str(i)],input=data,capture_output=True,check=True)
        peak,count=map(int,result.stderr.split())
        assert count==len(notes)
        if peak<27500:break
        scale*=25000/peak
    assert 0<peak<27500
    (out/f'p{i}').write_bytes(data.ljust(24576,b'\0'))
    x=np.frombuffer(result.stdout,'<i2').astype(float)
    (out/f'oracle{i}.pcm').write_bytes(result.stdout)
    rms=np.sqrt(np.mean(x.reshape(-1,1280)**2,axis=1))
    levels.append(np.minimum(15,np.rint(15*(rms/np.sort(rms)[-10])**.7)).astype(int))
    # Balance by active phrase strength rather than filling long rests.
    ref=np.percentile(rms[rms>5],86)
    weight=[1.25,.72,.42,.48,.81,.97,1.1,.69,.82,.47][i]
    meta.append(dict(name=name,node=nodes[i],events=count,scale=float(ref/weight),peak=peak,source='MIDI / native DDS'))
    print(name,count,peak,round(ref))
(out/'score.json').write_text(json.dumps(meta,indent=2))
shutil.copyfile(root/'synth/chapters.json',out/'chapters.json')
cuts=[c['tick'] for c in json.loads((out/'chapters.json').read_text())]+[3304]
with (out/'cues.h').open('w') as f:
    print('#define GROOVE 1\nstatic int cuts[]={'+','.join(map(str,cuts))+'};',file=f)
    for key,seq in [('hits',hits),('sing',levels[0]+16*levels[5]),('band',levels[6]+16*levels[4]),('harmony',levels[1])]:
        print('static unsigned char '+key+'['+str(len(seq))+']={',file=f)
        for j in range(0,len(seq),24):print(','.join(map(str,seq[j:j+24]))+',',file=f)
        print('};',file=f)
