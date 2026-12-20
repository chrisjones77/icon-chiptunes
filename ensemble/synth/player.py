"""Adapt the existing ARCNET player, retaining its timing and screen code."""
from pathlib import Path
here=Path(__file__).resolve().parent
def player(s):
    s=s.replace('#include "steps.h"','#include "pitch.h"\n#define U16 unsigned')
    engine=(here/'engine.h').read_text().replace('static perform(t)','''static read_event()
{
 memxcpy(my_ds(),&next,bank[0],attacks*8,8);
}
static perform(t)''')
    s=s[:s.index('static int levels')]+engine+s[s.index('static render_slot'):]
    s=s.replace('if (t<TICKS && part>=2) perform(t);\n else if (t<TICKS) decode(t);','if (t<TICKS) perform(t);')
    s=s[:s.index(' for(i=0;i<(part<2?8:6)')]+''' sprintf(path,"/pipe/p%d",part);
 if(!load_bank(path,&bank[0],24576U)) return 50;
 patches();
'''+s[s.index(' if(!screen_open())'):]
    s=s.replace(' for(i=0;i<1024;++i) levels[i]=step[i/8]*((i%8)*2-7);','')
    s=s.replace('"VOCALS","BACKING VOX"','"LEAD DDS","CHOIR DDS"')
    assert not any(k in s for k in ('decode(', 'sample_mix(', 'steps.h','/pipe/m','/pipe/s'))
    return s
