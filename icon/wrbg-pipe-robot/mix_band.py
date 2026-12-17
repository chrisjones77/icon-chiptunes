"""Set DAC instrument gains in the resident tables before playback."""
from pathlib import Path
import re
import numpy as np
root=Path(__file__).resolve().parent
prior=root.with_name('wrbg-pipe-suno')/'build'
s=(prior/'synth.h').read_text()
def table(m):
    name,vals=m[1],list(map(int,m[2].split(',')))
    if name=='step_hz':
        vals=[round(65536*440*2**((n-69)/12)/12500) if 20<=n<=103 else 0 for n in range(128)]
    else:
        vals=[round(x*.36) for x in vals]
    return name+'[] = {'+','.join(map(str,vals))+'}'
(root/'build/synth.h').write_text(re.sub(r'(\w+)\[\] = \{([^}]+)\}',table,s))
kit=(prior/'kit').read_bytes()
wave=np.frombuffer(kit[:-3304],'<i2')
(root/'build/kit').write_bytes((wave*.36).round().astype('<i2').tobytes()+kit[-3304:])
