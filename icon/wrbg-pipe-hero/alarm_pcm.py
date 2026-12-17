"""Interpolate the original alarm to the band DAC clock; split on a tick boundary."""
from array import array
from pathlib import Path
import sys
root=Path(__file__).resolve().parent/"build"
source=array("h")
source.frombytes((root/"alarm").read_bytes())
if sys.byteorder!="little": source.byteswap()
out=array("h")
for i in range((len(source)*25+15)//16):
    k,f=divmod(i*16,25)
    out.append(round((source[k]*(25-f)+source[min(k+1,len(source)-1)]*f)/25))
while len(out)%625: out.append(0)
if sys.byteorder!="little": out.byteswap()
raw=out.tobytes()
(root/"voice1").write_bytes(raw[:50000])
(root/"voice2").write_bytes(raw[50000:])
(root/"voice.h").write_text(f"#define VOICE2_BYTES {len(raw)-50000}U\n")
