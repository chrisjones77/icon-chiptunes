"""One-way optical guest telemetry. No sockets outside the local emulator's private Unix socket."""
import tempfile
import lab as l
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from functools import lru_cache
import time,struct,subprocess as sp,sys,json,wave,select,hashlib,os
from array import array
class Tank:
 def __init__(self):
  self.level=800;self.last=800;self.pump=self.tick=self.spill=self.unmet=self.served=self.added=0
  self.win=self.low=False;self.history=[800];self.events=['00   STATION READY']
 def apply(self,op):
  self.last=self.level
  if op=='r':self.__init__()
  elif op=='p':
   self.pump^=1;self.events.append('%02d   P-101  %s'%(self.tick,'ON' if self.pump else 'OFF'))
  elif op=='s':
   self.tick+=1
   self.added+=30*self.pump
   available=self.level+30*self.pump
   self.low=available<10
   self.served+=min(10,available);self.unmet+=max(0,10-available)
   self.spill+=max(0,available-1010)
   self.level=min(1000,max(0,available-10))
   self.history.append(self.level)
   self.win=self.last==900 and self.level==890 and not self.spill
   if (self.last>=900)!=(self.level>=900):
    self.events.append('%02d   LAH-101  %s'%(self.tick,'HIGH' if self.level>=900 else 'CLEAR'))
   if available>1010:self.events.append('%02d   SPILL  +20 L'%self.tick)
   if self.low:self.events.append('%02d   DEMAND UNMET'%self.tick)
  elif op!='':raise ValueError(op)
  assert 800+self.added==self.level+self.served+self.spill and self.served+self.unmet==10*self.tick
 def check(self,im):
  bits=sum((im.getpixel((474+12*i,462))[0]>120)<<i for i in range(12))
  expected=self.level//10+128*self.pump+256*bool(self.spill)+512*self.win+1024*self.low+2048
  if bits!=expected:raise ValueError(f'Guest telemetry {bits:03x} expected {expected:03x}')
  gauge=sum(im.getpixel((310,90+2*i))[1]>100 for i in range(100))
  if gauge!=self.level//10:raise ValueError(f'Gauge {gauge} differs')
  return (bits&127)*10,(bits>>7)&1
class Guest:
 def __init__(self):
  self.t=Tank();self.focus=0
 def action(self,op):
  if op:
   index='psr'.index(op)
   while self.focus!=index:
    sign=1 if index>self.focus else -1
    l.ci('icon2-mouse',0,103*sign,0);l.idle(.18);self.focus+=sign
   l.ci('icon2-audio',0,'start')
   l.ci('icon2-key',0,'49');l.idle(1.25 if op=='s' else .45)
   path=l.tmp/'part.wav'
   l.ci('icon2-audio',0,'save',path)
   with wave.open(str(path)) as w:
    assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(22050,1,2)
    a=array('h',w.readframes(w.getnframes()))
   if op=='s':
    onset=next(i for i,x in enumerate(a) if abs(x)>50)
    a=a[max(0,onset-150):]
    assert len(a)>21000
   else:a=[]
  else:a=[]
  self.t.apply(op)
  im=l.shot()
  for attempt in range(4):
   try:self.t.check(im);break
   except ValueError:
    if attempt==3:raise
    l.idle(.3);im=l.shot()
  assert im.getpixel((22+206*self.focus,390))[0]>150
  return im,a
def verify():
 t=Tank()
 for op in 'p'+'s'*5+'ps':t.apply(op)
 assert (t.level,t.served,t.added,t.win,t.events[-1])==(890,60,150,True,'06   LAH-101  CLEAR')
 for op in 'rp'+'s'*11:t.apply(op)
 assert t.spill==20 and sum('HIGH' in e for e in t.events)==1
 for op in 'r'+'s'*81:t.apply(op)
 assert t.level==0 and t.unmet==10 and t.low
def capture():
 verify();g=Guest()
 out=Path('evidence');out.mkdir(exist_ok=True)
 (out/'trace.jsonl').write_text('')
 for j,op in enumerate(['']+list('p'+'s'*11+'rp'+'s'*5+'ps')):
  im,a=g.action(op);t=g.t
  file=out/f'{j:02}.png';im.save(file)
  with wave.open(str(file.with_suffix('.wav')),'wb') as w:
   w.setparams((1,2,22050,0,'NONE',''));w.writeframes(bytes(a))
  rec=dict(frame=j,op=op,tick=t.tick,litres=t.level,pump=t.pump,spill=t.spill,served=t.served,events=t.events,win=t.win,peak=max(map(abs,a),default=0),sha256=hashlib.sha256(file.read_bytes()).hexdigest())
  with (out/'trace.jsonl').open('a') as f:f.write(json.dumps(rec)+'\n')
  print(j,op,t.level,t.spill,t.win,rec['peak'],flush=True)
 assert t.win
@lru_cache(None)
def font(size,bold):
 return ImageFont.truetype('/System/Library/Fonts/HelveticaNeue.ttc' if bold else '/System/Library/Fonts/Menlo.ttc',size,index=1 if bold else 0)
mint='#65f2d1';ink='#eff9f9';dim='#9bb4c5';amber='#ffc661';red='#ff8268'
class Studio:
 def __init__(self):
  self.gpu=sp.Popen(['./metalview'],stdin=sp.PIPE,stdout=sp.PIPE)
  self.angle=0
 def close(self):
  self.gpu.stdin.close();self.gpu.wait(timeout=4)
 def frame(self,t,im,clock,progress,op,dt):
  level,pump=t.check(im)
  self.angle+=dt*6*pump
  ratio=min(1,progress*4)
  f=(level*ratio+t.last*(1-ratio))/1000
  spill=op=='s' and t.last==1000 and pump
  self.gpu.stdin.write(f'{f} {pump+int(spill)} {clock} {self.angle}\n'.encode());self.gpu.stdin.flush()
  tank=Image.frombytes('RGBA',(640,480),self.gpu.stdout.read(640*480*4))
  view=Image.new('RGB',(1440,900),'#07111c');d=ImageDraw.Draw(view)
  def label(x,y,s,size=16,c=dim,b=False,anchor='lm'):
   d.text((x,y),s,fill=c,font=font(size,b),anchor=anchor)
  def card(x,y,w,h):
   d.rounded_rectangle((x,y,x+w,y+h),12,fill='#102030',outline='#24384a',width=2)
  label(48,44,'HONEYGRIT',34,ink,True);label(276,44,'CONNECTED',34,mint,True)
  label(1390,42,'WASI RIVER    /    TK-101    /    OFFLINE LAB',18,dim,False,'rm')
  card(44,86,664,554);card(732,86,664,554)
  label(62,117,'01   ICON2   /   QNX 2.05b',18,ink)
  label(690,117,'NODE 24',16,mint,False,'rm')
  label(750,117,'02   METAL   /   TANK CUTAWAY',18,ink)
  label(1377,117,'1,000 L',16,mint,False,'rm')
  view.paste(im,(56,146));view.paste(tank,(744,146))
  alert=red if level>=900 else mint
  label(764,177,f'{level} L',32,alert,True)
  label(764,210,'HIGH LEVEL' if level>=900 else 'LEVEL OK',15,alert)
  label(764,602,'P-101   '+('ON' if pump else 'OFF'),16,mint if pump else dim)
  card(44,658,664,138);card(732,658,664,138)
  label(65,686,'LEVEL  /  LAST 24 STEPS',15,dim)
  label(686,686,'T + %03d s'%t.tick,16,ink,False,'rm')
  def pt(i,v):return (68+i*26.5,779-v*.075)
  d.line((68,711,677,711),fill='#a85f47',width=2)
  pts=[pt(i,v) for i,v in enumerate(t.history[-24:])]
  if len(pts)>1:d.line(pts,fill=mint,width=3)
  for x,y in pts:d.ellipse((x-3,y-3,x+3,y+3),fill=mint)
  label(754,686,'EVENT HISTORY',15,dim)
  for j,msg in enumerate(t.events[-3:]):label(754,715+28*j,msg,16,red if 'HIGH' in msg or 'SPILL' in msg else ink)
  label(1374,686,'DELIVERED    SPILLED',15,dim,False,'rm')
  label(1260,729,str(t.served)+' L',23,ink,True,'rm')
  label(1374,729,str(t.spill)+' L',23,red if t.spill else ink,True,'rm')
  label(1374,770,'UNMET   %d L'%t.unmet,14,dim,False,'rm')
  label(48,847,'CLEAR!  /  890 L' if t.win else 'SPILL  /  RESET' if t.spill else 'HIGH  /  STOP THE PUMP' if level>=900 and pump else 'STEP TO CLEAR' if level>=900 else 'REACH 900 L, THEN CLEAR',20,amber if level>=900 or t.spill else mint,True)
  for i,(key,title) in enumerate(zip('psr',['P   Pump','S   Step +1s','R   Reset'])):
   x=738+i*222
   active=op==key and progress<.6
   d.rounded_rectangle((x,818,x+210,876),9,fill=mint if active else '#173046')
   label(x+105,847,title,19,'#081522' if active else ink,True,'mm')
  return view
def audio(a):
 return array('h',(max(-32767,min(32767,v*5)) for v in a)).tobytes()
def movie():
 st=Studio();fps=20;t=Tank();count=0
 raw=Path('evidence')
 with tempfile.TemporaryDirectory() as td:
  v=Path(td)/'video.mp4';song=Path(td)/'band.wav'
  enc=sp.Popen(['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1440x900','-r',str(fps),'-i','-','-c:v','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p',v],stdin=sp.PIPE)
  with wave.open(str(song),'wb') as w:
   w.setparams((1,2,22050,0,'NONE',''))
   for line in (raw/'trace.jsonl').read_text().splitlines():
    rec=json.loads(line);j=rec['frame'];op=rec['op'];t.apply(op)
    path=raw/f'{j:02}.png';im=Image.open(path)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==rec['sha256']
    with wave.open(str(path.with_suffix('.wav'))) as part:
     a=array('h',part.readframes(part.getnframes()))
    seconds=3 if j in (0,21) else 2 if j in (12,19) else 1
    w.writeframes(audio(a)[:44100*seconds].ljust(44100*seconds,b'\0'))
    for i in range(fps*seconds):
     frame=st.frame(t,im,count/fps,i/fps,op,1/fps)
     if i==12 and j in (6,12,21):frame.save(f'evidence/preview-{j}.png')
     enc.stdin.write(frame.tobytes());count+=1
  enc.stdin.close();assert enc.wait()==0;st.close()
  sp.run(['ffmpeg','-v','error','-y','-i',v,'-i',song,'-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart','TK-101.mp4'],check=True)
def packet(frame,samples):
 import io
 f=io.BytesIO()
 if samples:
  with wave.open(f,'wb') as w:
   w.setparams((1,2,22050,0,'NONE',''));w.writeframes(audio(samples))
 return struct.pack('<I',f.tell())+f.getvalue()+frame.convert('RGBA').tobytes()
def smoke():
 st=Studio()
 with wave.open('evidence/02.wav') as w:a=array('h',w.readframes(w.getnframes()))
 t=Tank();t.apply('p');t.apply('s')
 im=Image.open('evidence/02.png')
 pkt=packet(st.frame(t,im,1,.5,'s',.05),a);st.close()
 proc=sp.Popen(['./window','--smoke'],stdin=sp.PIPE,stdout=sp.PIPE)
 result,_=proc.communicate(pkt,timeout=12)
 assert result==b'psrq',result
 print('Window, button mapping, Metal frame and WAV decoding OK')
def live(exercise=False):
 verify()
 print('Starting a private LEXICON copy. Allow about one minute for Quantum C and network boot.',flush=True)
 st=Studio();window=None
 try:
  l.start();l.build();l.boot()
  g=Guest();im,a=g.action('')
  window=sp.Popen(['./window']+(['--exercise'] if exercise else []),stdin=sp.PIPE,stdout=sp.PIPE,bufsize=0)
  start=last=changed=time.monotonic();op=''
  while window.poll() is None:
   if select.select([window.stdout],[],[],0)[0]:
    op=window.stdout.read(1).decode()
    if not op or op=='q':break
    im,a=g.action(op)
    changed=time.monotonic()
   now=time.monotonic()
   frame=st.frame(g.t,im,now-start,now-changed,op,min(now-last,.15))
   data=memoryview(packet(frame,a))
   while data:data=data[window.stdin.write(data):]
   last=now;a=[]
   time.sleep(max(0,1/15-(time.monotonic()-now)))
  if exercise:
   assert g.t.win and g.t.level==890
   print('Native window to QNX to Metal complete',g.t.events)
  l.key('q')
 finally:
  if window:
   window.stdin.close();window.wait(timeout=6)
  st.close()
  if hasattr(l,'server'):l.stop()
if __name__=='__main__':
 if len(sys.argv)==1:live()
 elif sys.argv[1]=='exercise':live(True)
 elif sys.argv[1]=='movie':movie()
 elif sys.argv[1]=='test':verify();smoke()
 elif sys.argv[1]=='capture':
  try:l.start();l.build();l.boot();capture();l.key('q')
  finally:
   if hasattr(l,'server'):l.stop()
