from pathlib import Path
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
size=sys.argv[1]
p=next((Path.home()/f'.cache/huggingface/hub/models--Systran--faster-whisper-{size}.en/snapshots').iterdir())
model=WhisperModel(str(p),device='cpu',compute_type='int8',cpu_threads=4)
for folder in map(Path,sys.argv[2:]):
    out={}
    for f in sorted(folder.glob('*.wav')):
        pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-ar','16000','-ac','1','-f','f32le','-']),'<f4')
        seg,_=model.transcribe(pcm,language='en',beam_size=3,condition_on_previous_text=False)
        out[f.stem]=' '.join(s.text.strip() for s in seg)
    (folder/(size+'.json')).write_text(json.dumps(out,indent=2))
