"""Reuse the ten-node native build inputs. Keep the previous binary and disk intact."""
from pathlib import Path
import subprocess as sp,sys,os
os.umask(0o077)
here=Path(__file__).resolve().parent
root=here.parent
out=root/'build/wall'
ten=root/'build/ten'
tools=root.parents[1]/'icon-emu/target/release'
release=root.parent/'icon/wrbg-pipe-release/qnx'
def ci(*args):
    result=sp.check_output([tools/'icon-ci','--socket',sys.argv[1],*args],text=True)
    print(result.strip(),flush=True)
    return result
def run(cmd):
    return ci('run','--timeout','420',cmd)
s=(ten/'sync.h').read_text()
for a,b in [('peer[10]','peer[16]'),('i<=9','i<=15'),('m.role>9','m.role>15'),('PROBES 4','PROBES 3'),('nine virtual','fifteen virtual')]:
    assert a in s
    s=s.replace(a,b)
s=s.replace('if (!part) {','if (part) { while ((getchar()&255)!=32) ; }\n if (!part) {')
(out/'sync.h').write_text(s)
(out/'vsync.h').write_text(s.replace('clockseg=alloc_segment(2560);','clockseg=ring_seg;').replace('free_segment(clockseg);',''))
video=(ten/'graphics.h').read_text()
(out/'display.h').write_text(video[video.index('static screen_open'):])
ci('floppy-new')
for f in [here/'video.c',out/'display.h',out/'tiles.h',out/'vsync.h',out/'sync.h',root/'ten/player.c',ten/'steps.h',ten/'graphics.h',root/'ten/sampler.h',release/'font.h',ten/'hw.a']:
    ci('put','fd',f,'/'+f.name,'--text')
    run('copy 2:/'+f.name+' /tmp/'+f.name)
run('cd /tmp')
for name in ['hw.a','video.c','player.c']:
    log=run('cc /tmp/'+name+' -core')
    assert 'Assembling' in log and 'error' not in log.lower()
for name in ['video','player']:
    assert 'Total size is' in run('cc /tmp/'+name+'.o /tmp/hw.o s=4096 c=/tmp/'+name)
    run('copy /tmp/'+name+' 2:/'+name)
    ci('get','fd','/'+name,out/name)
