"""Independently reconstruct every alternating page before loading the QNX disk."""
from pathlib import Path
import ctypes,ctypes.util,struct
import numpy as np
b=Path(__file__).resolve().parents[1]/'build/wall'
lib=ctypes.CDLL(ctypes.util.find_library('lz4') or '/opt/homebrew/opt/lz4/lib/liblz4.dylib')
reference=np.load(b/'tiles.npz')['packed']
for k in range(6):
    pages=[bytearray(38400),bytearray(38400)]
    frame=0
    for bank in range(12):
        if frame==len(reference):break
        data=(b/f'v{k}{bank}').read_bytes()
        at=0
        while at<len(data):
            page=pages[frame%2]
            tag=struct.unpack_from('<H',data,at)[0]
            length=tag&32767
            at+=2
            if length:
                dst=ctypes.create_string_buffer(38400)
                size=lib.LZ4_decompress_safe(data[at:at+length],dst,length,38400)
                assert size>0
                raw=dst.raw[:size]
                if tag&32768:
                    assert size==38400
                    page[:]=raw
                else:
                    pos=0
                    while pos<len(raw):
                        start,count=struct.unpack_from('<HH',raw,pos)
                        pos+=4
                        if count==0:break
                        assert start+count<=38400
                        page[start:start+count]=raw[pos:pos+count]
                        pos+=count
                    assert pos==len(raw)
            y,x=k//3*240,k%3*160
            assert page==reference[frame,y:y+240,x:x+160].tobytes()
            at+=length
            frame+=1
        assert at==len(data)
    assert frame==len(reference)
    print(k+26,frame,'verified')
