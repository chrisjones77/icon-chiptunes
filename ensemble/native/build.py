"""Reuse the ten-node native build inputs. Keep the previous binary and disk intact."""
from pathlib import Path
import subprocess as sp,sys,os
os.umask(0o077)
here=Path(__file__).resolve().parent
root=here.parent
synth='--synth' in sys.argv
groove=synth or '--groove' in sys.argv
lab=groove or '--lab' in sys.argv
train=lab or '--train' in sys.argv
plant=train or '--plant' in sys.argv
out=root/('build/synth' if synth else 'build/groove' if groove else 'build/lab' if lab else 'build/train' if train else 'build/plant' if plant else 'build/opera')
ten=out/'headers' if synth else root/'build/ten'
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
hw=(ten/'hw.a').read_text()
if synth:
    sys.path.insert(0,str(root/'synth'))
    from player import player as synth_player
    hw=hw.replace('        seg 3\n',(root/'synth/phase.a').read_text()+'        seg 3\n')
(out/'hw.a').write_text(hw[:hw.rindex('        end')]+(here/'paint.a').read_text()+'        end\n')
player=root/'ten/player.c'
if plant:
    a=player.read_text()
    if synth:a=synth_player(a)
    a=a[:a.index('static panel()')]+(root/'plant/meter.h').read_text()+a[a.index('static start()'):]
    if groove:
        a=a[:a.index('static scope()')]+(root/'groove/meter.h').read_text()+a[a.index('static start()'):]
    video_source=(here/'video.c').read_text()
    a=a[:a.index('static unsigned movie_palette')]+video_source[video_source.index('static unsigned movie_palette'):video_source.index('static struct')]+a[a.index('static int colors'):]
    player=out/'player.c'
    player.write_text(a.replace('draw!=position/2','draw!=position/4').replace('draw=position/2','draw=position/4'))
extra=[]
if train:
    a=player.read_text()
    a=a.replace('#include "sync.h"','#define MUSICIAN 1\n#include "link.h"\n#include "sync.h"')
    a=a.replace('if (!part) {','if (!connect_unit()) return 63;\n if (!part) {')
    a=a.replace('scope();draw=position/4;', 'scope();draw=position/4;while(sent<=draw) {if(!publish(sent,level)) {err=64;break;}}')
    # If the last render crossed the DMA end, publish the tail before freeing RAM.
    a=a.replace('if(screen_seg) screen_close();', """if(!err && position==TICKS && sent<TICKS/4) {
  position=TICKS-1;
  scope();
  position=TICKS;
  while(sent<TICKS/4) {if(!publish(sent,level)) {err=64;break;}}
 }
 if(screen_seg) screen_close();""")
    assert 'position=TICKS-1;' in a
    a=a.replace('fclose(f);\n return err;', 'fprintf(f,"TX %d sent=%d check=%u\\n",ids[part],sent,digest[0]);\n fclose(f);\n return err;')
    assert 'connect_unit()' in a and 'publish(sent' in a and 'TX %d' in a
    player.write_text(a)
    art=(here/'scene.h').read_text()
    (out/'brush.h').write_text(art[art.index('static int wave'):art.index('static title')]+art[art.index('static disc'):art.index('#ifdef GROOVE')])
    extra=[out/'brush.h',root/'train/link.h',root/'train/unit.c']
if lab:
    (out/'unit.c').write_text(('#define GROOVE 1\n' if groove else '')+'#define LAB 1\n'+extra.pop().read_text())
    extra.extend([out/'unit.c',root/'lab/station.h',root/'lab/relay.h',root/'lab/top.c'])
if groove:extra.extend([root/'groove/stage.h',root/'groove/lights.h'])
ci('floppy-new')
for f in [here/'video.c',here/'scene.h',out/'display.h',out/'cues.h',out/'vsync.h',out/'sync.h',player,out/'pitch.h' if synth else ten/'steps.h',ten/'graphics.h',*([] if synth else [root/'ten/sampler.h']),release/'font.h',out/'hw.a']+extra:
    ci('put','fd',f,'/'+f.name,'--text')
    run('copy 2:/'+f.name+' /tmp/'+f.name)
run('cd /tmp')
for name in ['hw.a','video.c','player.c']+(['unit.c'] if train else [])+(['top.c'] if lab else []):
    log=run('cc /tmp/'+name+' -core')
    assert 'Assembling' in log and 'error' not in log.lower()
for name in ['video','player']+(['unit'] if train else [])+(['top'] if lab else []):
    assert 'Total size is' in run('cc /tmp/'+name+'.o /tmp/hw.o s=4096 c=/tmp/'+name)
    run('copy /tmp/'+name+' 2:/'+name)
    ci('get','fd','/'+name,out/name)
# QNX 2 load records can interleave code (0) and data (1) in 4000-byte
# chunks. Reassemble the code by its segment offset, not its file offset.
exe=(out/'video').read_bytes()
code=bytearray(int.from_bytes(exe[2:4],'little'))
pos=14
while pos<len(exe):
    tag,segment=exe[pos:pos+2]
    off=int.from_bytes(exe[pos+2:pos+4],'little')
    size=int.from_bytes(exe[pos+4:pos+6],'little')
    pos+=6
    assert tag==2 and segment in (0,1) and pos+size<=len(exe)
    if segment==0:
        assert off+size<=len(code)
        code[off:off+size]=exe[pos:pos+size]
    pos+=size
assert bytes.fromhex('558bec06575351528e46048b7e06bba000') in code, 'paint linked outside CODE'
