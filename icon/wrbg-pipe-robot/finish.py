"""Package a verified guest capture and editable robot singer."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np

root=Path(__file__).resolve().parent
build=root/'build'
out=root/'dist'
video=out/'WRBG-Pipe-Robot-Band.mp4'
disk=video.with_suffix('.img')
receipt=(build/'receipt.txt').read_text()
controls=(build/'controls.txt').read_text()
assert 'ticks=3304/3304 passes=1 notes=595 underruns=0' in receipt
assert 'alarms=1 joined=1 faults=0 control=0' in receipt
assert 'play=1/1 mute=2 seek=1 reset=1' in controls
assert 'underruns=0' in controls and 'joined=1 faults=0 control=0' in controls
peak=float(np.max(np.abs(np.fromfile(build/'speaker.f32','<f4'))))
gain=min(4,.84/peak)
subprocess.run(['ffmpeg','-v','error','-y','-i',str(build/'picture.mp4'),'-f','f32le','-ar','22050','-ac','1','-i',str(build/'speaker.f32'),'-map','0:v','-map','1:a','-c:v','copy','-af',f'volume={gain}','-c:a','aac','-b:a','96k','-shortest','-movflags','+faststart',str(video)],check=True)
pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(video),'-map','0:a','-f','f32le','-'])
decoded=float(np.max(np.abs(np.frombuffer(pcm,'<f4'))))
assert decoded<1
streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,duration,nb_frames,width,height','-of','json',str(video)]))['streams']
assert streams[0]['nb_frames']=='2520' and float(streams[1]['duration'])>167.9
signal=json.loads((build/'signal.json').read_text())
report=dict(guest=receipt.splitlines(),controls=controls.splitlines(),signal=signal,streams=streams,
            raw_peak=peak,capture_gain=gain,decoded_peak=decoded,disk_sha256=hashlib.sha256(disk.read_bytes()).hexdigest())
(build/'verification.json').write_text(json.dumps(report,indent=2))
zipname=out/'WRBG-Pipe-Robot-Band-Source.zip'
with ZipFile(zipname,'w',ZIP_DEFLATED) as z:
    for p in [*root.glob('*.py'),root/'README.md',*root.glob('qnx/*'),*root.glob('recorder/**/*')]:
        if p.is_file():z.write(p,str(p.relative_to(root.parent)))
    for name in ('rwaves','rnoise','rframes1','rframes2','kit','title','score','score.h','kit.h','voice.h','synth.h','verification.json','native-link.txt','voice.log'):
        p=build/name
        z.write(p,str(p.relative_to(root.parent)))
    for name in ('Vocals.mid','Vocals.wav'):
        p=root.with_name('wrbg-pipe-suno')/'assets'/name
        z.write(p,str(p.relative_to(root.parent)))
with ZipFile(zipname) as z: assert z.testzip() is None
print(json.dumps(report,indent=2))
