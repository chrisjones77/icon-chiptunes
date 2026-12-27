import cv2 as c, numpy as np,subprocess as sp,hashlib,json,pathlib
root = pathlib.Path(__file__).resolve().parent
if pathlib.Path.cwd() != (root / 'build').resolve():
    raise SystemExit('Run from beavers/build to keep historical evidence intact')
q = pathlib.Path('QA-River')
q.mkdir(exist_ok=True)
if not __debug__:
    raise SystemExit('Verification needs Python assertions')

files=['Dam-Paddles.mp4','Dam-River.mp4']
report={}
for f in files:
 sp.run(['ffmpeg','-v','error','-xerror','-i',f,'-f','null','-'],check=True)
 report[f]=dict(sha=hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest(),audio=sp.check_output(['ffmpeg','-v','error','-i',f,'-map','0:a','-c','copy','-f','hash','-']).decode().strip(),streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=duration,nb_frames,r_frame_rate,width,height','-of','json',f]))['streams'])
a,b=map(c.VideoCapture,files)
thumb=[];bands=[];top=[];motion=[];delta=[];last=None;tail=[];old=[]
for i in range(3050):
 x=a.read()[1];y=b.read()[1];assert x.shape==y.shape==(360,640,3)
 diff=c.absdiff(x,y)
 top.append(diff[:288].mean());delta.append(diff[288:].mean())
 if last is not None:motion.append(c.absdiff(last,y).mean())
 last=y
 if i in [0,125,375,493,625,866,995,1150,1337,1500,1556,1671,1730,1787,1845,1902,2017,2150,2250,2350,2458,2668,2846,2871,2897,2997,3049,2016]:
  thumb.append(c.resize(y,(320,180),interpolation=c.INTER_AREA))
  bands.append(y[33:90,92:548])
 if i in [0,3,6,9,12,15,18,21,24,27,30,33,36,39,42,45]:tail.append(y[288:,:160]);old.append(x[288:,:160])
assert not a.read()[0] and not b.read()[0]
def grid(rows,n,name):assert c.imwrite(str(q/name),np.vstack([np.hstack(rows[j:j+n]) for j in range(0,len(rows),n)]))
def detail():
 cap=c.VideoCapture(files[1])
 samples=[]
 for n in (1556,1575,1600,1660,0,2235,2250,2256,2270,3049):
  cap.set(c.CAP_PROP_POS_FRAMES,n)
  ok,frame=cap.read()
  assert ok
  samples.append(frame[:90] if 1556<=n<=1660 else frame[273:])
 cap.release()
 assert c.imwrite(str(q/'detail.png'),np.vstack(samples))
detail()
grid(thumb,4,'timeline.png');grid(bands,2,'signs.png');grid(old[:4]+tail,4,'motion.png')
report.update(upper_max_mean_absolute_difference=max(top),min_frame_change=min(motion),lower_change_ranges=np.flatnonzero(np.diff(np.r_[False,np.array(delta)>6,False])).tolist())
assert report[files[0]]['audio']==report[files[1]]['audio'] and min(motion)>0
assert all(r['streams'][0]['r_frame_rate']=='25/1' for r in (report[f] for f in files))
print(report);(q/'metrics.json').write_text(json.dumps(report,indent=2))
