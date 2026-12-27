from PIL import Image,ImageDraw,ImageFont
import numpy as np,math,sys,subprocess,random
from math import sin,cos,pi
from functools import lru_cache
data=np.load('dam.npz');v=data['power'];v=np.minimum(1,v/np.maximum(.008,np.percentile(v,98,axis=1,keepdims=True)))
K='#100f25';N='#211934';P='#3b2443';W='#fff1c5';G='#ffbd45';O='#f87d34';R='#d13341';D='#851e39';F='#c66931';B='#733434';H='#f79746';U='#57efdb';J='#218e96';Y='#155976';L='#39608b';A='#84b9d5';T='#fcd781';I='#ffe990'
def box(x,y,w,h,c):d.rectangle((x,y,x+w-1,y+h-1),c)
def ov(x,y,w,h,c,b=None,z=1):d.ellipse((x-w,y-h,x+w,y+h),c,b,z)
def ln(p,c,w=1):d.line(p,c,w,joint='curve')
def poly(p,c):d.polygon(p,c)
def star(x,y,c,n=3):box(x-n,y,2*n+1,1,c);box(x,y-n,1,2*n+1,c)
@lru_cache(None)
def font(s,f):return ImageFont.truetype('/System/Library/Fonts/Supplemental/'+['Impact.ttf','DIN Condensed Bold.ttf','Rockwell.ttc'][f],s)
def txt(x,y,t,s,c,f=0,b=0):
 h=font(s,f);l,q,r,m=h.getbbox(t);d.text((x-(l+r)//2,y-(q+m)//2),t,font=h,fill=c,stroke_width=b,stroke_fill=K)
def canvas(w,h,c):
 global im,d
 im=Image.new('RGB',(w,h),c);d=ImageDraw.Draw(im);d.fontmode='1'
def lamp(x,y,c):
 box(x-2,y-5,5,6,K);ov(x,y+2,4,5,c,K);box(x-1,y,2,3,W)
def face(x,y,j,m,blink,look,sing):
 c=[U,R,G,J][j]
 for a in [-1,1]:
  ov(x+34*a,y-16,12,13,B,K,3);ov(x+34*a,y-16,7,8,F);ov(x+34*a,y-15,4,5,D)
 ov(x,y,40,34,B,K,3);ov(x,y-1,36,30,F);ov(x,y+6,31,23,H)
 for a in [-1,1]:
  u=x+14*a
  poly([(x+30*a,y+1),(x+44*a,y+1),(x+40*a,y+7),(x+46*a,y+9),(x+31*a,y+18)],K)
  poly([(x+28*a,y),(x+40*a,y+3),(x+35*a,y+7),(x+41*a,y+10),(x+27*a,y+17)],F)
  if blink:ln([(u-8,y-1),(u,y-6),(u+8,y-1)],K,3)
  else:
   ov(u,y-4,10,12,W,K,2);ov(u+look,y-3,5,8,K);box(u+look-3,y-8,3,4,W)
  ln([(u-8,y-16+a*2),(u,y-19-int(3*sing)),(u+8,y-16-a*2)],K,3)
 ov(x,y+18,17,6+round(m*9),K);ov(x,y+20+round(m*7),10,2+round(m*3),R)
 for a in [-1,1]:
  ov(x+13*a,y+10,16,9,T,B,1)
  for h in range(3):box(x+(11+h*4)*a,y+9+h%2*3,2,2,B)
  for h in range(2):ln([(x+22*a,y+10+h*4),(x+43*a,y+5+h*9)],K,1)
  box(x+(1 if a==1 else -8),y+15,7,9,W)
 ov(x,y+4,11,7,K);ov(x-3,y+1,4,2,W)
 if j==1:
  poly([(x-36,y-21),(x-23,y-43),(x+4,y-53),(x+29,y-48),(x+50,y-27),(x+27,y-33),(x+30,y-16)],K)
  poly([(x-32,y-20),(x-21,y-41),(x+5,y-50),(x+27,y-45),(x+45,y-30),(x+19,y-37),(x+27,y-20)],R)
  ln([(x-18,y-38),(x+6,y-46),(x+20,y-42)],'#ff6554',3);ov(x+47,y-27+int(4*sin(phase)),8,8,W,K,2)
  box(x-36,y-27,72,12,K);box(x-33,y-25,66,8,W);box(x-30,y-19,60,2,T)
 elif j==0:
  ov(x,y-24,32,20,J,K,3);ov(x,y-42,8,8,U,K,2);box(x-39,y-28,78,14,K);box(x-36,y-26,72,10,U)
  for h in range(-5,6):box(x+h*6,y-25,2,8,J)
 elif j==2:
  ov(x,y-20,33,23,G,K,3);box(x-39,y-24,78,9,K);box(x-36,y-22,72,4,O);box(x-5,y-41,10,16,O);ov(x,y-31,9,9,K);ov(x,y-31,6,6,W if sing else U)
 else:
  ov(x,y-27,31,14,Y,K,3);box(x-30,y-30,60,9,J);ov(x,y-20,46,5,K);ln([(x-38,y-21),(x+38,y-21)],U,2)
  if not blink:
   for a in [-1,1]:
    u=x+14*a;box(u-12,y-12,25,14,K);box(u-10,y-10,21,9,Y);ln([(u-6,y-3),(u-1,y-10)],U,2)
   box(x-5,y-9,11,3,K)
def paw(x,y):
 ov(x,y,11,10,B,K,2);ov(x,y-2,9,7,H);box(x-5,y-4,2,5,F);box(x,y-5,2,6,F)
def banjo(x,y,e):
 u=x-18;v=y+77
 ln([(u,v),(u+104,v-61)],K,20);ln([(u,v),(u+104,v-61)],B,14)
 for h in range(8):
  t=30+h*8;ln([(u+t-3,v-.59*t-6),(u+t+3,v-.59*t+6)],T,1)
 for r,c in [(36,K),(33,G),(30,B),(28,K),(26,W),(22,T),(20,W)]:ov(u,v,r,r,c)
 for h in range(12):ov(u+round(31*cos(h*pi/6)),v+round(31*sin(h*pi/6)),1,1,W)
 for h in range(4):ln([(u-17,v+7+h*2),(u+104,v-65+h*2)],B)
 ln([(u-14,v+15),(u+60,v-29),(u+56,v-45)],B,2);ov(u+56,v-45,4,4,W,K)
 ln([(u-14,v+4),(u-6,v+20)],K,3)
 for z in (0,8):
  for a in (-1,1):ov(u+94+z+a*5,v-56-z*.6+a*8,3,3,W,K)
 paw(u-4+int(e*7),v-6+int(e*15+3*sin(4*phase)));paw(u+64+round(8*sin(phase*.32)),v-33-round(5*sin(phase*.32)))
def beaver(j,x,y):
 e=[bass,pick,drum,keys][j];m=[va,lead,vb,vc][j]
 dy=int(3*sin(phase+.8*j)-5*e);dx=int(4*sin(.5*phase+j)+1.5*sin(phase+j))
 ov(x,y+117,58,6,N);ov(x-43,y+88,22,27,K);ov(x-43,y+87,19,24,B)
 for r in range(4):ln([(x-56,y+72+r*9),(x-35,y+80+r*9)],K,2)
 for a in [-1,1]:ov(x+a*23,y+110,19,9,B,K,3)
 ov(x,y+67,47,48,K);ov(x,y+68,43,43,[Y,D,P,Y][j])
 for z in range(-4,5):box(x+z*8,y+41,2,51,[J,R,L,J][j])
 ov(x,y+37+dy,45,11,K);ov(x,y+37+dy,42,8,[U,R,G,U][j])
 for a in [-1,1]:
  ov(x+a*39,y+65,15,21,B,K,3);ov(x+a*39,y+63,10,16,F)
 face(x+dx,y+dy,j,m,(i+j*39)%93<3 or m>.77 and j!=1 and i%46<7,int(2*sin(phase*.23+j)),m>.3)
 if j==1:banjo(x,y,e)
 elif j==0:
  u=x-48
  for z,r in [(66,25),(91,32)]:ov(u,y+z,r,r,B,K,3);ov(u,y+z,r-6,r-6,F)
  ln([(u,y+102),(u-13,y-26)],K,13);ln([(u,y+102),(u-13,y-26)],O,7)
  for z in range(4):ln([(u+z*3,y+95),(u-16+z*3,y-25)],W,1);ov(u-13+7*(-1)**z,y-26+z*6,3,3,G,K)
  paw(u-9,y+20+int(7*sin(phase/2)));paw(u+12+round(9*e),y+68)
 elif j==2:
  for a in [-1,1]:
   u=x+36*a;h=y+49-int(29*e*(1 if a==1 else .56));ln([(u,y+65),(x+11*a,h)],K,5);ln([(u,y+65),(x+11*a,h)],T,3);paw(u,y+65)
   box(u-27,y+81,55,29,K);box(u-24,y+82,49,23,R);ov(u,y+80,27,8,W,K,2)
   for z in range(3):box(u-18+z*18,y+88,3,17,T)
  ov(x,y+100,27,25,Y,K,3);ov(x,y+100,21,20,K);star(x,y+100,G,9)
 else:
  box(x-70,y+68,140,38,K);box(x-67,y+71,134,9,J)
  for z in range(16):
   u=x-64+z*8;box(u,y+81,7,18,W if z!=(i//4)%16 else G)
   if z%7 not in (2,6):box(u+5,y+81,5,10,K)
  for a in [-1,1]:paw(x+a*28+int(10*sin(phase*.5)),y+68+round(e*12))
 if harmony:
  u=x+(-41 if j==1 else 38);h=y+18
  ln([(u,y+117),(u,h+15)],K,4);ln([(u,y+117),(u,h+15)],A)
  ov(u,h,10,15,K);ov(u,h,7,12,A)
  for z in range(5):box(u-6,h-8+4*z,12,2,K)
  box(u-2,h+11,5,4,U)
def sky():
 canvas(640,360,K)
 for h in range(17):box(0,h*13,640,13,(21+3*h,22+4*h,48+5*h))
 for x in range(-20,680,23):
  y=random.randint(113,179)
  for k in range(5):poly([(x,y+14*k),(x-9-k*3,y+22+14*k),(x+9+k*3,y+22+14*k)],Y)
 for x in [18,48,503,524,579]:
  z=77+x%59;box(x,z,17,134,N);box(x+3,z,5,118,P)
  for h in range(3):box(x,z+9+h*10,17,4,R)
  box(x-2,z-1,21,3,W)
 for x in range(0,640,80):
  y=150+x%31;box(x,y,80,78,N);box(x,y,80,4,A)
  for j in range(6):box(x+8+11*j,y+12,7,15,G if random.random()>.3 else Y)
 for h in range(4):box(0,197+h*8,640,8,[A,W,L,N][h])
 box(0,228,640,132,K)
 for j in range(11):
  y=229+j*13;box(0,y,640,11,[P,N,'#48263d'][j%3]);box(0,y,640,1,'#663548')
  for x in range(j*31%75,640,100):box(x,y,2,11,K)
 return im
random.seed(42);back=sky()
def backdrop(t):
 global im,d
 im=back.copy();d=ImageDraw.Draw(im);d.fontmode='1'
 # Two banks of moving beams and snow behind the players.
 for j in range(4):
  x=78+157*j;u=x+round(86*sin(t*1.29+j*2))
  for r in range(-4,5):
   ln([(x,24),(u+r*18,263)],[(32,93,119),(119,78,71),(102,54,91),(41,83,122)][j],2)
 for k in range(130):
  x=(57*k+int(t*13)+int(5*sin(k+t)))%640;y=(k*91+k*k+int(t*(11+k%21)))%231
  if k%9==0:star(x,y,W if k%2 else A,2)
  else:box(x,y,2,2,A if k%4 else W)
 for n in range(41):
  x=n*16;y=6+int(17*abs(sin(n*pi/10)))
  if n:ln([(x-16,last),(x,y)],K,3)
  last=y;lamp(x,y+5,[R,U,G,W][(n+int(beat*2))%4])
 for j in range(4):
  x=78+j*157;box(x-12,0,24,23,K);box(x-8,15,16,6,[U,G,R,A][j])
 for x in [3,624]:
  box(x,28,13,213,K)
  for y in range(30,231,20):ln([(x,y),(x+12,y+10),(x,y+20)],L,2)
def kit(x,y,j,e):
 c=[U,G,R][j]
 ov(x,y+31,37,6,Y);ov(x,y+30,33,4,U)
 ov(x,y+17,27,18,B,K,2)
 for a in (-1,1):ov(x+22*a,y-10,7,8,F,K,2)
 ov(x,y,26,22,F,K,2)
 for a in (-1,1):
  u=x+9*a
  ov(u,y-2,7,8,W);ov(u+1,y-2,4,6,K);box(u-1,y-6,2,3,W)
  ov(u,y+7,11,6,T)
  ln([(u+a*7,y+6),(x+a*29,y+3)],K)
  ov(x+a*20,y+22-int(6*e),7,6,H,K,2)
 ov(x,y+2,7,5,K);ov(x,y+14,10,4+round(e*7),K)
 box(x-5,y+11,4,6,W);box(x+1,y+11,4,6,W)
 box(x-25,y-20,50,8,K);box(x-23,y-19,46,5,c)
 ov(x,y-18,6,6,K);ov(x,y-18,4,4,W if e>.4 else c)
 for h in range(2):
  if e>.24:star(x+(-1 if h else 1)*33,y-10-h*9,G,2+int(e*3))
def frame(n):
 global beat,i,phase,lead,bass,pick,drum,keys,va,vb,vc,volume,harmony,im,d
 i=n;t=i/25;h=np.interp(t,data['starts'],np.arange(len(data['starts'])));b=min(len(data['sections'])-1,int(h));sec=int(data['sections'][b]);bpm=int(data['bpm'][b])
 beat=h*4;phase=2*pi*beat
 pick,pulse,fiddle,bass,mand,drum,teeth,slap,va,vb,vc=v[:,i]
 keys=max(mand,pulse,fiddle);lead=teeth;volume=(slap+pick+drum+keys)*.25;harmony=False
 backdrop(t)
 huge=56<=b<60 or b==95
 volley=12<=b<16 or 28<=b<32 or 44<=b<52 or 72<=b<76 or 88<=b<92
 if huge:
  # A giant kit rises through the ice.
  old=im
  canvas(100,78,'#00ff00')
  j=b%3 if b!=95 else 0
  kit(50,35,j,[va,vb,vc][j])
  scale=4 if b==95 else 3
  boss=im.resize((scale*100,scale*78),0)
  mask=Image.fromarray((np.any(np.array(boss)!=[0,255,0],axis=2)*255).astype('uint8'))
  im=old;d=ImageDraw.Draw(im);d.fontmode='1'
  for z in range(22):
   a=z*pi/11+.04*t
   ln([(320,218),(320+int(280*cos(a)),218+int(126*sin(a)))],Y,6)
  im.paste(boss,(320-50*scale+int(21*sin(phase*.25)),200-35*scale+int(9*sin(phase))),mask)
  for j in [0,2]:beaver(j,90 if j==0 else 550,150+int(14*sin(phase)))
 else:
  for j,(x,y) in enumerate([(84,153),(239,166),(399,146),(552,155)]):
   lift=int((16 if volley else 8)*max(0,sin(phase*.5+j*1.8)))
   if sec>=5 or volley:
    for k in range(6):
     box(x-45+16*k,246,8,22+int(17*sin(t*17+j+k)),[G,O,R][k%3])
   beaver(j,x+int((8 if volley else 3)*sin(phase*.5+j)),y-lift+int(6*sin(phase*.25)))
  if volley or sec>=5:
   for z in range(36):
    x=int((z*127+40*t)%640);y=int((z*29+t*(73+z%4*21))%270)
    if y<94 or y>226 or x%160<23:box(x,y,4,6,[U,G,R,W][z%4])
 if not huge and (volley or 52<=b<64 or sec>=5):
  for j in range(4):
   x=[152,320,476,608][j];u=(h*.5+j*.27)%1
   y=241-round(108*4*u*(1-u))
   x+=round((1 if j==3 else 7)*sin(2*pi*u))
   ln([(x-20,y-16),(x-29,y-24)],G,2)
   kit(x,y,j%3,[va,vb,vc][j%3])
 box(0,288,640,72,Y)
 for k in range(55):
  box((k*47-i*(k%3+1))%640,291+k*29%69,6+k%23,2,[J,A,L][k%3])
 for j in range(12):
  x=24+53*j;y=317+int(4*sin(phase/2+j))
  if j in (3,4,6,7,9):continue
  if sec>=5 or volley:
   # Smaller swimmers stay in the gaps between the three front-row soloists.
   x={0:27,1:79,2:131,5:252,8:384,10:514,11:590}[j]
   y=323-int((8+7*slap)*abs(sin(phase/2+j)))
   scene=im
   canvas(80,66,'#00ff00')
   kit(40,26,j%3,[va,vb,vc][j%3])
   sprite=im.resize((56,46),0)
   mask=Image.fromarray(np.any(np.array(sprite)!=[0,255,0],axis=2).astype('uint8')*255)
   im=scene;d=ImageDraw.Draw(im);d.fontmode='1'
   im.paste(sprite,(x-28,y-18),mask)
   continue
  # Swimming kits with flat crosshatched paddles and a lateral wake.
  a=-1 if j<6 else 1
  x={0:29,1:78,2:127,5:259,8:506,10:556,11:606}[j]
  cx=x-8*a;cy=311+round(2*sin(phase/2+j))
  ov(cx,327,14,13,B,K,2)
  for side in (-1,1):
   ov(cx+side*11,cy-9,5,5,F,K,2)
  ov(cx,cy,15,13,F,K,2)
  for side in (-1,1):
   ov(cx+side*5,cy-2,3,4,W);ov(cx+side*5-a,cy-2,2,3,K)
   ov(cx+side*4,cy+4,6,4,T)
  box(cx-2,cy+7,5,4,W);box(cx,cy+7,1,4,K)
  ov(cx,cy+2,4,3,K)
  u=x+a*round(3+3*sin(phase*.5+j)+2*slap)
  w=337+round(7*slap+2*sin(phase*.5+j))
  ov(u,w+7,19,4,J)
  for side in (-1,1):
   box(u+side*14-6,w+9,12,2,U)
   if slap>.35:box(u+side*16-5,w+12,10,1,A)
  def pt(dx,dy):return (u+a*dx,w+dy-round(dx*.13))
  rim=[(-18,-5),(-11,-10),(10,-10),(18,-6),(19,2),(13,9),(-10,9),(-18,4)]
  pts=[pt(*p) for p in rim]
  poly(pts,'#995048');ln(pts+[pts[0]],K,2)
  for sign in (-1,1):
   for k in range(-2,3):
    lo=max(-7,-15-k*8);hi=min(7,15-k*8)
    ln([pt(k*8+lo,sign*lo),pt(k*8+hi,sign*hi)],P,2)
  ln([pt(-10,-8),pt(9,-8)],H)
 for j,e in enumerate([va,vb,vc]):
  kit(187+j*131,315-int(e*11+2*sin(phase*.5+j)),j,e)
  cx=187+j*131
  width=[52,96,100][j]
  box(cx-width//2,338,width,22,K)
  box(cx-width//2,338,width,2,[U,G,R][j])
  txt(cx,348,['PIP','GNAWBERT','BIG CHISEL'][j],18,W,0)
 box(93,33,454,57,K);box(96,36,448,51,[J,D,B,Y][sec%4]);box(100,39,440,45,N)
 phrase=['BIONIC BEAVER','TAIL SLAP','COPPER WIRE','BANJO  vs  CHIP FIDDLE','STUMP DANCE','OVERDRIVE','UP THE CREEK','BIONIC BEAVER'][sec]
 if sec==4:phrase=['PIP','GNAWBERT','BIG CHISEL'][b%3] if h<60 else 'THE WHOLE LODGE'
 if 12<=b<16:phrase='RELEASE THE KITS'
 if 28<=b<32:phrase='TEETH IN THE GEARBOX'
 if 44<=b<52:phrase='THREE-WAY PICK OFF'
 if 52<=b<56:phrase='WHO TOUCHED THE TEMPO?'
 if 56<=b<60:phrase=['BIG CHISEL','PIP','GNAWBERT','REWIND THE DAM'][b-56]
 if 60<=b<64:phrase='ALL PAWS ON DECK'
 if 72<=b<76:phrase='THE LODGE HAS LIFT-OFF'
 if 88<=b<95:phrase='THE BRAKES WERE WOOD'
 if b==95:phrase='... ONE MORE?' if h>95.47 else 'THE END'
 if 96<=b<100:phrase='PIP SAID FASTER'
 if b==100:phrase='DAM OVERDRIVE'
 txt(320,55,phrase,27,G)
 txt(320,76,'BLISTERING BLUEGRASS BEATS' if sec in (0,7) else 'BIONIC BEAVERS    /    '+str(bpm)+' BPM',16,W,1)
 if sec==4:
  if b%3==0 and int(h*2)%2:star(137,51,U,7)
  for side in [-1,1]:
   for k in range(4):star(320+side*(160+16*k),65+int(8*sin(phase+k)),[U,G,R,W][k],2+int(3*slap))
 for x in [54,584]:
  box(x-22,41,44,39,K);txt(x,55,str(bpm),23,U if sec<6 else G);txt(x,73,'BPM',11,W,1)
 return im
if 'inspect' in sys.argv:
 for b in [3,13,57,90,95]:
  frame(round(25*(data['starts'][b]+.53))).save(str(b)+'-look.png')
 sys.exit()
if __name__=='__main__':
 frame(3).save('Dam-River.png')
 cmd='ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 640x360 -r 25 -i - -i Dam-Overdrive.m4a -c:v libx264 -threads 1 -crf 21 -maxrate 1000k -bufsize 2000k -g 50 -pix_fmt yuv420p -c:a copy -movflags +faststart Dam-River.mp4'.split()
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
  for n in range(v.shape[1]):p.stdin.write(frame(n).tobytes())
  p.stdin.close();assert p.wait()==0
