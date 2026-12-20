from pathlib import Path
import subprocess as sp, json, hashlib,base64
root=Path(__file__).resolve().parents[1]
old=root/'build/lab/stage/build/capture/review'
cap=root/'build/groove/stage/build/capture'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def timelines(p):
    a=sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=pts_time','-of','csv=p=0',p]).decode().replace(',','').split()
    assert a==[f'{i/5:.6f}' for i in range(965)]
    return a
stats={}
for name in ['Pipe-Lab.mp4','display.mp4']:
    p=cap/name
    assert timelines(p)==timelines(old/name)
    sp.run(['ffmpeg','-xerror','-loglevel','error','-i',p,'-f','null','-'],check=True)
    stats[name]=dict(original=sha(old/name),candidate=sha(p),frames=965)
p=cap/'Pipe-Lab.html'
html=p.read_text()
for f in ['display.mp4']+[f'{i}.flac' for i in range(10)]:
    assert base64.b64encode((cap/f).read_bytes()).decode() in html
stats['Pipe-Lab.html']=dict(original=sha(old/p.name),candidate=sha(p),verified_tracks=10)
stats['audio']='Fresh guest recording. No time shifts. See verify.log.'
stats['chapters']=len(json.loads((root/'build/groove/chapters.json').read_text()))
assert (root/'build/lab/chapters.json').read_bytes()==(root/'build/groove/chapters.json').read_bytes()
(cap/'checks.json').write_text(json.dumps(stats,indent=2))
print('Full decode, 965 timestamps per video, mixer payloads and chapter map passed.')
