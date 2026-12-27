"""Review only the two rendered command lines. Do not print login fields."""
from take import *
from PIL import Image
o=Image.new('RGB',(320,len(ids)*20))
for i,n in enumerate(ids):
    a=Image.frombytes('RGBA',(640,240),(cap/f'command/{n}.rgba').read_bytes())
    o.paste(a.crop((0,220,320,240)),(0,i*20))
o.save(base/'commands.png')
from console_crop import public_command
frame=Image.frombytes('RGBA',(640,240),(cap/'command/1.rgba').read_bytes())
if '--synth' in sys.argv:
    frame=public_command(frame)
else:
    assert not re.search('login:|password:',(cap/'command/1.txt').read_text(),re.I)
frame.save(base/'lex.png')
