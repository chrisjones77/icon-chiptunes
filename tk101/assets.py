from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os,sys
os.chdir(Path(__file__).resolve().parent)
root=Path.home()/'code/river-keepers'
sys.path.insert(0,str(root/'qnx/icon2'))
import pump_score
for name,i in zip(['roll','chop','bell'],[0,2,4]):
 Path(name).write_bytes(pump_score.phrase(i))
src=(root/'build/qnx-icon2/pumpart').read_bytes()[:23040]
art=Image.frombytes('L',(320,144),bytes(b for p in src for b in (p&15,p>>4)))
def canvas(w,h,b=0):
 global im,d
 im=Image.new('L',(w,h),b);d=ImageDraw.Draw(im)
def txt(x,y,s,size=11,c=1,anchor='lm'):
 f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',size)
 d.fontmode='1';d.text((x,y),s,fill=c,font=f,anchor=anchor)
def pack():
 a=im.tobytes();return bytes(i|j<<4 for i,j in zip(a[::2],a[1::2]))
canvas(320,240)
d.rectangle((0,0,319,23),4)
txt(8,12,'RIVER KEEPERS',13,2);txt(312,12,'TK-101   /   WASI RIVER',11,7,'rm')
im.paste(art.crop((0,0,128,144)).resize((112,126),0),(8,31))
txt(9,166,'QUACK  /  PUMP OPS',10,2)
d.rectangle((133,30,181,156),outline=1,width=2)
for i in range(11):d.line((182,145-i*10,187,145-i*10),fill=7)
d.line((131,55,186,55),fill=10,width=2)
txt(193,39,'STORAGE   /   LITRES',10,7)
txt(193,92,'LAH-101    900 L',11,10)
txt(193,112,'PUMP IN    30 L/s',11,3)
txt(193,128,'DEMAND   10 L/s',11,1)
txt(193,151,'P-101',12)
for i,t in enumerate(['PUMP','STEP +1s','RESET']):
 x=8+i*103
 d.rectangle((x,194,x+96,223),fill=4)
 txt(x+48,209,t,12,1,'mm')
txt(8,231,'TRACKBALL + ACTION     P / S / R     Q QUIT',9,7)
bank=pack()
for s in '0123456789 ':
 canvas(24,32);txt(12,16,s,29,1,'mm');bank+=pack()
for s in ['OFF','ON']:
 canvas(54,16);txt(4,8,s,13,3 if s=='ON' else 2);bank+=pack()
for s,c in [('FILL TO 900 L. THEN CLEAR THE ALARM.',7),('HIGH! SWITCH OFF, THEN STEP.',10),('SPILL! RESET AND TRY EARLIER.',10),('890 L! ALARM CLEAR. NICE WORK!',3),('LOW! TURN THE PUMP ON.',2),('PUMP OFF. STEP TO CLEAR.',2)]:
 canvas(304,16,4);txt(152,8,s,11,c,'mm');bank+=pack()
Path('panel').write_bytes(bank)
