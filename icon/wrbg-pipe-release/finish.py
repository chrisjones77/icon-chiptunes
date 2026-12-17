"""Verify the captured film against the native raster, mux DAC audio, and package."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import correlate
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.with_name('wrbg-pipe-hero-band')))
from compare import read_take
from check_cuts import detect

B = ROOT/'build'
D = ROOT/'dist'
name = 'WRBG-Pipe-Release-Visuals'
movie = D/(name+'.mp4')
chapters = json.loads((ROOT/'assets/timeline.json').read_text())['chapters']
receipt = (B/'receipt.txt').read_text()
controls = (B/'controls.txt').read_text()
assert 'ticks=3304/3304 passes=1 notes=595 underruns=0' in receipt
assert 'alarms=1 joined=1 faults=0 control=0' in receipt
assert 'play=1/1 mute=2 seek=1 reset=1' in controls
audio, onset, _, scale = read_take(ROOT)
baseline, old_onset, _, old_scale = read_take(ROOT.with_name('wrbg-pipe-robot'))
title_scores=[]
for t in (47.64,81.9,141.02):
    correlations=[]
    for delta in np.arange(.05,.85,.10):
        i=round((old_onset+(t+delta)*old_scale)*22050)
        j=round((onset+(t+delta)*scale)*22050)
        ref=baseline[i:i+1323].astype(float)
        window=audio[j-442:j+1323+442].astype(float)
        power=correlate(window**2,np.ones(len(ref)),'valid')
        norm=np.maximum(np.sqrt(np.maximum(0,power))*np.linalg.norm(ref),1e-12)
        correlations.append(float(np.max(correlate(window,ref,'valid')/norm)))
    title_scores.append(round(float(np.median(correlations)),3))
peak = float(np.max(np.abs(audio)))
gain = min(4,.84/peak)
def ff(*args):
    return subprocess.check_output(['ffmpeg','-v','error','-y',*map(str,args)])
ff('-i',B/'picture.mp4','-f','f32le','-ar','22050','-ac',1,'-i',B/'speaker.f32',
   '-map','0:v','-map','1:a','-c:v','copy','-af',f'volume={gain}','-c:a','aac',
   '-b:a','96k','-shortest','-movflags','+faststart',movie)
decoded_peak = float(np.max(np.abs(np.frombuffer(ff('-i',movie,'-map','0:a','-f','f32le','-'),'<f4'))))
assert decoded_peak < 1
frames = np.load(B/'reference-frames.npz')
packed = frames['packed'].reshape(-1,180,160)
index = np.empty((len(packed),180,320),'u1')
index[:,:,::2] = packed & 15
index[:,:,1::2] = packed >> 4
palette = frames['palette'].astype('int16')
times = frames['ticks']/20
def shot(path,t,w,h):
    raw = ff('-ss',f'{t:.5f}','-i',path,'-frames:v',1,'-vf',f'scale={w}:{h}:flags=area','-f','rawvideo','-pix_fmt','rgb24','-')
    return Image.frombytes('RGB',(w,h),raw)
montage = Image.new('RGB',(760,5*265+24),(12,22,32))
pen = ImageDraw.Draw(montage)
pen.text((4,2),'Official release R02',fill='white')
pen.text((420,2),'Captured ICON2 framebuffer',fill='white')
first_seen,matches=detect(movie,index,palette,times,chapters,onset,scale)
checks=[]
for i,c in enumerate(chapters):
    t = (c['start']+c['end'])/2
    mid=t
    capture_t,t,_,_=min(matches[i],key=lambda row:abs(row[1]-mid))
    cap = shot(movie,capture_t,320,240)
    pixels = np.asarray(cap)[18:198].astype('int16')
    candidates = np.flatnonzero((frames['ticks']>=round(c['start']*20)) & (times>=t-6) & (times<=t+.3))
    errors = [np.abs(pixels-palette[index[k]]).mean() for k in candidates]
    best = int(candidates[np.argmin(errors)])
    err = float(min(errors))
    checks.append(dict(scene=c['scene'],source_midpoint=mid,audio_time=round(t,2),first_seen_song_time=first_seen[i],cut_delay=round(first_seen[i]-c['start'],2),closest_frame_tick=int(frames['ticks'][best]),mean_rgb_error=round(err,2)))
    if i in (1,8,11,18,19):
        y=24+[1,8,11,18,19].index(i)*265
        montage.paste(shot(B/'reference.mp4',t,384,216),(4,y+12))
        montage.paste(cap,(420,y))
        pen.text((5,y+243),f"{t:.1f}s   {c['headline']}",fill='white')
assert max(c['mean_rgb_error'] for c in checks)<12,checks
montage.save(D/'official-and-icon2.png')
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,nb_frames,duration,width,height','-of','json',movie]))['streams']
assert probe[0]['nb_frames']=='2520' and float(probe[1]['duration'])>167.9
report=dict(guest=receipt,controls=controls,streams=probe,art_frames=len(times),chapter_checks=checks,
            robot_title_correlations=title_scores,audio_offset=onset,audio_scale=scale,raw_peak=peak,capture_gain=gain,decoded_peak=decoded_peak,
            disk_sha256=hashlib.sha256((D/(name+'.img')).read_bytes()).hexdigest())
(B/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
with ZipFile(D/(name+'-Source.zip'),'w',ZIP_DEFLATED) as z:
    for p in [*ROOT.glob('*.py'),ROOT/'README.md',*ROOT.glob('assets/*'),*ROOT.glob('qnx/*'),*ROOT.glob('recorder/**/*'),
              *B.glob('*.h'),*(p for p in B.glob('movie*') if p.name[5:].isdigit()),B/'frames.json',B/'verification.json',B/'native-link.txt']:
        if p.is_file():z.write(p,p.relative_to(ROOT.parent))
with ZipFile(D/(name+'-Source.zip')) as z:assert z.testzip() is None
print(json.dumps(report,indent=2))
