from pathlib import Path
from subprocess import check_output,Popen,run
import os,sys,tempfile,shutil,time
from PIL import Image
os.chdir(Path(__file__).resolve().parent)
home=Path.home()
r=home/'code/river-keepers'
rom=home/'Applications/ICON Emulator.app/Contents/Resources/icon1_rom_rel2.11_combined.bin'
cli=r/'build/emu/target/release/icon-cli'
client=home/'code/icon-emu/target/release/icon-ci'
def ci(*s):
 return check_output([client,'--socket',sock,*map(str,s)],text=True,timeout=90)
def idle(t): ci('idle',t)
def key(s,t=2):
 ci('icon2-type',0,s)
 idle(t)
def shot():
 ci('icon2-screenshot',0,tmp/'frame.ppm')
 return Image.open(tmp/'frame.ppm').convert('RGB')
def build():
 ci('floppy-new')
 for name in ['panel.c','hw.a','panel','roll','chop','bell','run']:
  path=Path(name)
  if name=='hw.a':
   path=tmp/name
   path.write_text((r/'qnx/icon2/ports.a').read_text()+(r/'qnx/hw.a').read_text())
  ci('put','fd',path.absolute(),'/'+name,*(['--text'] if name.endswith(('.a','.c')) or name=='run' else []))
  print(ci('run','copy 2:/'+name+' /tmp/'+name),file=sys.stderr)
 for cmd in ['cd /tmp','cc /tmp/hw.a -core','cc /tmp/panel.c -core','cc /tmp/panel.o /tmp/hw.o s=4096 c=/tmp/tank']:
  result=ci('run','--timeout',120,cmd)
  print(result,file=sys.stderr)
 assert 'Total size is' in result
def start():
 global tmp,sock,server
 tmp=Path(tempfile.mkdtemp(dir='/tmp',prefix='tk101-'))
 sock=str(tmp/'q.sock')
 run(['cp','-c',r/'build/icon2/dev.img',tmp/'lab.img'],check=True)
 server=Popen([cli,'serve','--socket',sock,'--rom',rom,'--hd',tmp/'lab.img','--workstations','0','--ram-kb','1024'],stdout=sys.stderr)
 for i in range(80):
  if Path(sock).exists():break
  time.sleep(.05)
 ci('power',0);idle(30);ci('login',0)
def boot():
 ci('icon2',0,'on',24,'video');idle(100)
 key('root\\r');key('superuser\\r',5)
 key('sh /tmp/run\\r',8)
def stop():
 try:ci('quit')
 except Exception: server.terminate()
 server.wait(timeout=10)
 shutil.rmtree(tmp)
