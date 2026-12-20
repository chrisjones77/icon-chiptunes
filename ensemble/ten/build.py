"""Build the ten-node cartridge using a private, logged-in QNX development guest."""
from pathlib import Path
from fast import routines
import subprocess as sp,sys,os
os.umask(0o077)
here=Path(__file__).resolve().parent
root=here.parent
headers='--synth-headers' in sys.argv
out=root/('build/synth/headers' if headers else 'build/ten')
if headers and len(sys.argv)==3:out=Path(sys.argv[2])
if headers:out.mkdir(parents=True,exist_ok=True)
tools=root.parents[1]/'icon-emu/target/release'
release=root.parent/'icon/wrbg-pipe-release/qnx'
socket=sys.argv[1]
def ci(*args):
    result=sp.check_output([tools/'icon-ci','--socket',socket,*args],text=True)
    print(result.strip(),flush=True)
    return result
def run(cmd):
    return ci('run','--timeout','420',cmd)
video=(release/'player.c').read_text()
(out/'graphics.h').write_text(video[video.index('static pixel('):video.index('/* Fill the following')])
audio=(release/'audio.c').read_text()
load=audio[audio.index('static load_bank('):audio.index('/* Render one oscillator')]
arm=audio[audio.index('static arm('):audio.index('static start_stream(')]
sync=(root/'sync.c').read_text().replace('peer[4]','peer[10]').replace('i<=3','i<=9').replace('m.role>3','m.role>9').replace('PROBES 6','PROBES 4').replace('TARGET 6000','TARGET 4600').replace('10000-in_word','20480-in_word').replace('i<16;', 'i<64;').replace('goal>9500','goal>5000').replace('i<200;', 'i<2400;').replace('1,2400','1,24000').replace('alloc_segment(1250)','alloc_segment(2560)').replace('12500 Hz','6400 Hz').replace('three virtual','nine virtual')
(out/'sync.h').write_text(load+arm+sync)
hw=(release/'hw.a').read_text()
sampler=(root.parent/'icon/wrbg-qsb-sampler/qnx/hw.a').read_text()
sampler=sampler[sampler.index('<sample_mix>:'):sampler.index('; Mix one wavetable')]
rewind=(root/'rewind.a').read_text().replace('#10000','#20480').replace('#5000','#10240').replace('5000-word','10240-word')
(out/'hw.a').write_text(hw.replace('        seg 3\n',rewind+routines()+sampler+'        seg 3\n        export <sample_mix>\n        export <decode40>\n        export <vertical>\n        export <rewind_ring>\n'))
if headers:sys.exit()
(out/'ten.c').write_text(('#define TESTPULSE 1\n' if '--calibration' in sys.argv else '')+(here/'player.c').read_text())
ci('floppy-new')
for f in [out/'ten.c',out/'steps.h',out/'sync.h',out/'graphics.h',here/'sampler.h',release/'font.h',out/'hw.a']:
    ci('put','fd',f,'/'+f.name,'--text')
    run('copy 2:/'+f.name+' /tmp/'+f.name)
run('cd /tmp')
for name in ['ten.c','hw.a']:
    log=run('cc /tmp/'+name+' -core')
    assert 'Assembling' in log and 'error' not in log.lower()
assert 'Total size is' in run('cc /tmp/ten.o /tmp/hw.o s=4096 c=/tmp/ten')
run('copy /tmp/ten 2:/ten')
ci('get','fd','/ten',out/'ten')
