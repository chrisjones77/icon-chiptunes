"""Match excerpt RMS so differences in arrangement remain easy to hear."""
import json, subprocess
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
def excerpts(video,receipt):
    info=json.loads(Path(receipt).read_text())
    samples=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',video,'-ac','1','-ar','22050','-f','f32le','-']),'<f4')
    for start in (39,169):
        t=np.arange(8*22050)/22050
        index=((start+t)*info['clock_scale']+info['onset_offset'])*22050
        clip=np.interp(index,np.arange(len(samples)),samples)
        clip*=np.minimum(1,np.minimum(t,8-t)*80)
        yield clip/np.std(clip)
old=excerpts('../wrbg-qsb-suno/dist/QSB-Suno.mp4','../wrbg-qsb-suno/dist/verification.json')
new=excerpts('build/QSB-Light.mp4','build/verification.json')
reel=np.concatenate([np.r_[clip,np.zeros(11025)] for pair in zip(old,new) for clip in pair])
write('dist/Before-and-after.wav',22050,np.int16(reel*16000/np.max(abs(reel))))
