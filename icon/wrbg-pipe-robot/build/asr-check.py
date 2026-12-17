from faster_whisper import WhisperModel
from pathlib import Path
import sys
p=next((Path.home()/'.cache/huggingface/hub/models--Systran--faster-whisper-small.en/snapshots').iterdir())
m=WhisperModel(str(p),device='cpu',compute_type='int8',cpu_threads=4)
for f in sys.argv[1:]:
 import subprocess, numpy as np
 pcm=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",f,"-ar","16000","-ac","1","-f","f32le","-"]),"<f4")
 s,_=m.transcribe(pcm,language='en',beam_size=3,condition_on_previous_text=False)
 print(Path(f).name,' '.join(i.text for i in s),flush=True)
