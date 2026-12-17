"""Give each take equal RMS across two passages, with a shared peak ceiling."""
import json,subprocess,sys
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
takes=[]
for video,receipt in [(sys.argv[1],None),('../wrbg-qsb/dist/Quantize-Something-Blue-ICON2.mp4','../wrbg-qsb/dist/verification.json'),('build/Quantize-Something-Blue-ICON2.mp4','build/verification.json')]:
    info=json.loads(Path(receipt).read_text()) if receipt else {}
    data=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',video,'-ac','1','-ar','22050','-f','f32le','-']),'<f4')
    times=np.arange(22050*8)/22050
    sections=[]
    for start in (39,169):
        sample=((start+times)*info.get('clock_scale',1)+info.get('onset_offset',0))*22050
        clip=np.interp(sample,np.arange(len(data)),data)
        clip*=np.minimum(1,np.minimum(times,8-times)*80)
        sections.append(clip/np.std(clip))
    takes.append(sections)
reel=np.concatenate([np.r_[take[i],np.zeros(11025)] for i in range(2) for take in takes])
write('dist/QSB-comparison.wav',22050,np.int16(reel*29000/np.max(abs(reel))))
