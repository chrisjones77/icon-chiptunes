"""Build a private four-part edition without editing the archived score or release."""
from pathlib import Path
import shutil, subprocess, sys, re
root=Path(__file__).resolve().parent
src=root.parent/'icon/wrbg-pipe-release'
b=root/'build'
b.mkdir(exist_ok=True)
stage=b/'stage'
for name in ('qnx','build'):
    (stage/name).mkdir(parents=True,exist_ok=True)
for f in list((src/'qnx').iterdir())+list((src/'build').glob('*.h')):
    shutil.copyfile(f,stage/f.relative_to(src))
shutil.copyfile(src/'build_native.py',stage/'build_native.py')
def edit(file,changes):
    path=stage/'qnx'/file
    s=path.read_text()
    for old,new in changes:
        assert s.count(old)==1,old
        s=s.replace(old,new)
    path.write_text(s)
edit('audio.c',[
 ('static struct transport tx;', 'static struct transport tx;\nstatic int part;'),
 ('audio_task()','audio_task(role)\nint role;'),
 (' set_priority(7);',' part=role;\n set_priority(7);'),
 ('   if (tick<ALARM_START+40)','   if (part==0) {\n   if (tick<ALARM_START+40)'),
 ('  } else {\n   memxcpy(my_ds(),&beat','   }\n  } else {\n   if (part==3) {\n   memxcpy(my_ds(),&beat'),
 ('   if (score[tick]) {','   }\n   if (part==1 && score[tick]) {'),
 ('if (harmony[tick])','if (part==2 && harmony[tick])'),
 ('if (bass[tick])','if (part==3 && bass[tick])'),
 ('   sing(tick);','   if (!part) sing(tick);'),
 ('if (last_seen==ALARM_START','if (!part && last_seen==ALARM_START'),
 (' && load_bank("/pipe/voice1"', ';\n if (!part) score_ok=score_ok && load_bank("/pipe/voice1"'),
 (' score_ok=score_ok && load_bank("/pipe/kit"', ' if (part==3) score_ok=score_ok && load_bank("/pipe/kit"'),
 (' score_ok=score_ok && load_bank("/pipe/rframes1"', ' if (!part) score_ok=score_ok && load_bank("/pipe/rframes1"'),
 ('  if (score[last_seen] && (!last_seen || score[last_seen-1]!=score[last_seen])) ++tx.tones;', '''  if (part==1 && score[last_seen] && (!last_seen || score[last_seen-1]!=score[last_seen])) ++tx.tones;
  if (part==2 && harmony[last_seen] && (!last_seen || harmony[last_seen-1]!=harmony[last_seen])) ++tx.tones;
  if (part==3 && bass[last_seen] && (!last_seen || bass[last_seen-1]!=bass[last_seen])) ++tx.tones;''')
])
edit('player.c',[
 ('static draw_shell()', (root/'panel.c').read_text()+'\nstatic draw_shell()'),
 ('"WASI RIVER BLUEGRASS"','"THE PIPE SAYS WHO?"'),
 ('"ICON2 / DAC"','players[instrument]'),
 (' set_priority(8);',''' if (argc!=3 || argv[2][0]<'0' || argv[2][0]>'3') return 1;
 instrument=argv[2][0]-'0';
 if (instrument) {
  receipt=fopen(instrument==1?"/pipe/score":instrument==2?"/pipe/harmony":"/pipe/bass","r");
  if (!receipt || fread(notes,1,SCORE_TICKS,receipt)!=SCORE_TICKS) return 1;
  fclose(receipt);
 }
 set_priority(8);'''),
 ('audio_task();','audio_task(instrument);'),
 ('!load_movie()', '(!instrument && !load_movie())'),
 ('\n command(PLAY,0);','\n /* Wait at READY for the conductor. */'),
 ('  draw_movie();','  if (instrument) draw_part(); else draw_movie();'),
 ('if (argc==2)', 'if (argc==3)'),
 ('cmd==INIT?1200:160','cmd==INIT?6000:160'),
])
edit('control.h',[('unsigned passes,','int probes,rtt,goal,syncerr;\n unsigned passes,')])
edit('audio.c',[
 ('static start_stream()', 'static prime()'),
 (' arm(0);\n io_out(0xF7E0,9);','}\n'+(root/'sync.c').read_text()+'\nstatic start_stream()\n{\n prime();\n arm(0);\n io_out(0xF7E0,9);'),
 ('   if (score_ok) transport_command();',"""   if (score_ok && tx.command==PLAY && !tx.probes && !tx.syncerr) {
    tx.syncerr=ensemble();
    if (tx.syncerr) ++tx.faults;
    previous=contact=(unsigned)get_ticks();
   } else if (score_ok) transport_command();""")
])
edit('player.c',[
 ('cmd==INIT?6000:160','(cmd==INIT || cmd==PLAY)?6000:160'),
 (' /* Wait at READY for the conductor. */',' if (instrument) command(PLAY,0);'),
 (' if (receipt!=stdout)',r""" fprintf(receipt,"BAND probes=%d rtt=%d target=%d error=%d\n",view.probes,view.rtt,view.goal,view.syncerr);
 if (receipt!=stdout)""")
])
edit('hw.a',[('        seg 3\n        export <unpack_frame>',(root/'rewind.a').read_text()+'        seg 3\n        export <rewind_ring>\n        export <unpack_frame>')])
edit('audio.c',[('  out_word(0xF6CA,4);\n  offset=WORDS-in_word(0xF6C8);\n  arm(offset);','  rewind_ring();\n  offset=WORDS*2-in_word(0xF6C8);')])
# Diagnostic disk only. Insert a shared 32-sample pulse after rendering normally.
if '--calibration' in sys.argv:
    sys.argv.remove('--calibration')
    anchor=' offset=((tick-origin)%RING)*sizeof(block);'
    edit('audio.c',[(anchor,""" if (tick%200==0 || tick==3300) {
  memset(block,0,sizeof(block));
  memset(block,126,64);
 }
"""+anchor)])
if __name__=='__main__':
    subprocess.run([sys.executable,stage/'build_native.py',*sys.argv[1:]],check=True)
