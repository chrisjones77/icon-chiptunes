"""Verify the Suno export and prepare one independently decodable bank set per guest."""
from pathlib import Path
import hashlib, json, subprocess, sys, wave, zipfile
import numpy as np
from scipy.signal import resample_poly
here=Path(__file__).resolve().parent
out=here.parent/'build/ten'
out.mkdir(mode=0o700,parents=True,exist_ok=True)
src=Path(sys.argv[1])
digest=hashlib.sha256(src.read_bytes()).hexdigest()
assert digest=='ad846fc5998c5ca57ce9c1d39750d9a74e3fd11ba4d972aa9cedf248c36c8369'
subprocess.run(['cc','-O3',here/'encode.c','-o',out/'encode'],check=True)
roles=['Vocals','Backing Vocals','Synth','Keyboard','Brass','Bass','Drums','Percussion','Guitar','FX']
nodes=[24,16,17,18,19,20,21,22,23,25]
steps=[0]+[round(3700**(i/126)) for i in range(127)]
(out/'steps.h').write_text('static int step[128]={\n'+',\n'.join(','.join(map(str,steps[i:i+12])) for i in range(0,128,12))+'};\n')
meta=[]
with zipfile.ZipFile(src) as z:
    assert z.testzip() is None
    for i,role in enumerate(roles):
        name=f'The Pipe Says Who (SCADA Chiptune) ({role})'
        assert z.read(name+'.mid')==(here.parents[1]/'icon/wrbg-pipe-suno/assets'/f'{role}.mid').read_bytes()
        if i>=2:
            meta.append(dict(name=role,node=nodes[i]))
            continue
        with wave.open(z.open(name+'.wav')) as w:
            assert w.getparams()[:4]==(2,2,48000,7929600)
            pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).mean(axis=1)
        x=resample_poly(pcm,2,15,window=('kaiser',7.5))
        assert x.size==3304*320
        scale=22800/np.max(np.abs(x))
        target=np.rint(x*scale).astype('<i2')
        ref=out/f'ref{i}.pcm'
        data=subprocess.check_output([out/'encode','8',ref],input=target.tobytes())
        assert len(data)==3304*128
        for j,a in enumerate(range(0,len(data),57344)):
            (out/f's{i}{j}').write_bytes(data[a:a+57344])
        y=np.fromfile(ref,'<i2').astype(float)
        meta.append(dict(name=role,node=nodes[i],scale=scale,snr=float(20*np.log10(target.std()/(target-y).std())),bytes=len(data)))
        print(meta[-1],flush=True)
(out/'parts.json').write_text(json.dumps(meta,indent=2))
