/* Each screen draws into its own inactive video page. One unit is 2x2 pixels. */
static int frame,beat,bass,step,scene,age,alarm,accent,blink;
static int wave[]={0,2,4,5,6,5,4,2,0,-2,-4,-5,-6,-5,-4,-2};
static rect(x,y,w,h,c)
int x,y,w,h,c;
{
 if(x<0) {w+=x;x=0;}
 if(y<0) {h+=y;y=0;}
 if(x+w>160) w=160-x;
 if(y+h>120) h=120-y;
 if(w>0 && h>0) paint(other+2,(unsigned)y*320+x,w,h+h,c*4369);
}
static text(x,y,s,c,z)
int x,y,c,z;
char *s;
{
 int a,b,k,m;
 while(*s) {
  for(k=0;glyph_keys[k] && glyph_keys[k]!=*s;++k) ;
  if(glyph_keys[k]) for(b=0;b<7;++b) {
   m=glyphs[k][b];
   for(a=0;a<5;++a) if(m&(16>>a)) rect(x+a*z,y+b*z,z,z,c);
  }
  x+=6*z;
  ++s;
 }
}
static title(s,c)
char *s;
int c;
{
 int z,n;
 n=strlen(s);
 z=n<=6?4:(n<=8?3:2);
 rect(0,0,160,34,0);
 rect(3,2,154,1,c);
 rect(3,32,154,1,2);
 text(81-n*3*z,17-7*z/2,s,c,z);
}
static disc(x,y,r,c)
int x,y,r,c;
{
 int i,w;
 w=r;
 for(i=0;i<=r;++i) {
  while(w*w+i*i>r*r) --w;
  rect(x-w,y+i,w+w+1,1,c);
  if(i) rect(x-w,y-i,w+w+1,1,c);
 }
}
#ifdef GROOVE
#include "stage.h"
#endif
static eyes(x,y,d)
int x,y,d;
{
 int i,h;
 h=blink?2:11;
 for(i=-1;i<2;i+=2) {
  rect(x+i*d-6,y,13,h,5);
  if(!blink) {
   rect(x+i*d-3+wave[(frame/4)&15]/3,y+2,6,9,0);
   rect(x+i*d-2,y+3,2,2,3);
  }
 }
}
static grin(x,y)
int x,y;
{
 int h;
#ifdef GROOVE
 if(x==72) {singmouth(x,y);return;}
 h=3+(kick+brass)/5;
#else
 h=3+step+beat*4;
#endif
 rect(x-12,y,24,h,0);
 rect(x-10,y,8,2,5);
 rect(x-1,y,8,2,5);
 if(h>5) rect(x-6,y+h-3,13,3,9);
}
static pipe()
{
 int i,x,k;
 rect(0,83,160,18,0);
 rect(0,85,160,13,2);
 rect(0,86,160,2,4);
 rect(0,90,160,6,1);
 for(i=0;i<5;++i) {
  x=(frame*4+i*32)%160;
  rect(x,91,7,4,accent);
  rect(x+7,92,3,2,5);
 }
 for(k=9;k<160;k+=134) {
  rect(k,81,8,20,1);
  rect(k+1,81,5,18,3);
  rect(k+1,83,5,3,5);
 }
}
static dial()
{
 int i,a,x,y;
 disc(80,70,34,0);
 disc(80,70,31,3);
 disc(80,70,28,1);
 for(i=8;i<=16;++i)
  rect(79+wave[(i+4)&15]*4,69+wave[i&15]*4,3,3,i>13?9:7);
#ifdef GROOVE
 a=alarm?14+kick/6:8+low/2;
#else
 a=alarm?15+(frame&1):10+step;
#endif
 for(i=0;i<21;++i) {
  x=wave[(a+4)&15]*i/6;
  y=wave[a&15]*i/6;
  rect(79+x,69+y,3,3,11);
 }
 disc(80,70,5,9);
 text(63,81,scene==6?"SELF OK":"PSI 42",5,1);
}
static stack()
{
 int i,j,h;
 for(j=0;j<6;++j) {
#ifdef GROOVE
  h=(j==0?kick:(j==1?low:(j==2?voice:(j==3?brass:(j==4?step*3:kick)))));
  h=alarm?7+h/5:1+h/2;
#else
  h=alarm?7+((j+frame)%4):1+((frame+j*3)%7);
#endif
  if(scene==22) h=1;
  rect(26+j*18,39,16,47,0);
  for(i=0;i<h;++i)
   rect(27+j*18,81-i*6,14,5,(i>6?9:(i>4?10:6)));
 }
 rect(18,38,124,2,5);
 if(alarm) text(55,90,"FULL",11,2);
}
static robot()
{
 int i,y;
 char *s;
#ifdef GROOVE
 y=47-kick/2;
#else
 y=43-bass*3;
#endif
 rect(77,y-9,6,10,4);
 rect(74,y-11,12,6,beat?11:9);
 rect(32,y+8,96,31,2);
 rect(39,y,82,48,14);
 rect(43,y+3,74,40,1);
 rect(46,y+6,68,17,0);
 for(i=0;i<9;++i) rect(47+8*i,y+36,5,4,i<step+4?7:2);
 if(scene==11 || scene==14) {
  s=(age<12?"999":"1000");
  text(59,y+8,s,11,2);
 } else if(scene==12 && age>=112) text(48,y+9,"RESTART",9,1);
 else eyes(80,y+9,17);
 if(alarm) text(52,y+25,"GREEN",7,2);
 else grin(80,y+25);
}
static horn()
{
 int i,x,y;
#ifdef GROOVE
 y=51-brass/2-kick/4;
#else
 y=48-step;
#endif
 rect(65,63,30,42,8);
 rect(70,63,7,42,10);
 for(i=0;i<2;++i) {
  x=i?111:28;
  rect(x,y+9,22,21,10);
  rect(x+4,y+5,12,6,11);
  rect(i?130:22,y,8,38,9);
  rect(i?131:23,y,4,35,11);
#ifdef GROOVE
  if(beat || brass>4) {
#else
  if(beat) {
#endif
   rect(i?142:9,y+16,10,4,11);
   rect(i?142:12,y+6,6,4,5);
  }
 }
 rect(44,y,72,43,8);
 rect(48,y+2,64,37,10);
 rect(51,y+3,58,4,11);
 eyes(80,y+9,14);
 grin(80,y+24);
}
static human()
{
 int y,h;
#ifdef GROOVE
 y=51-low/2;
#else
 y=46-bass*2;
#endif
 rect(34,y+35,76,26,14);
 rect(40,y+39,61,5,3);
 rect(47,y,50,37,8);
 rect(50,y+3,44,32,10);
#ifdef GROOVE
 /* Sideburns, moustache and neckerchief for the lead operator. */
 rect(48,y+8,4,15,15);rect(92,y+8,4,15,15);
 rect(56,y+21,14,3,15);rect(74,y+21,14,3,15);
 rect(54,y+23,4,4,15);rect(87,y+23,4,4,15);
 rect(57,y+37,29,5,9);rect(69,y+41,7,5,9);
 rect(43,y+37,7,14,3);rect(88,y+37,7,14,3);
#endif
 eyes(72,y+10,10);
 grin(72,y+24);
 rect(47,y-5,50,11,11);
 rect(53,y-10,38,6,11);
 rect(40,y+3,66,5,9);
 rect(67,y-11,10,14,10);
#ifdef GROOVE
 h=scene==3?(age<24?age:24):kick;
#else
 h=scene==3?(age<24?age:24):step;
#endif
 rect(94,84-h,34,9,10);
 rect(113,72-h,18,27,3);
 rect(113,71-h,18,6,5);
 rect(117,78-h,4,17,4);
 if(scene==3) for(h=0;h<3;++h) rect(119+wave[(frame+h*3)&15],44-h*5,4,3,5);
}
static book()
{
 int i;
 rect(42,42,76,60,8);
 rect(46,45,68,53,11);
 rect(62,38,36,11,2);
 rect(67,40,26,5,4);
 for(i=0;i<4;++i) {
  rect(54,55+10*i,6,6,0);
  if(i<=((age/8)%6)) rect(55,56+10*i,4,4,6);
  rect(64,56+10*i,29+(i%3)*5,3,1);
 }
}
static hand()
{
 int x;
#ifdef GROOVE
 x=kick;
#else
 x=step*2;
#endif
 rect(65,39,61,58,2);
 rect(69,43,53,50,0);
 disc(92,66,16,8);
 disc(92,64,12,beat?7:9);
 rect(15,65,39+x,23,14);
 rect(44+x,62,26,24,10);
 rect(50+x,60,34,8,11);
 rect(45+x,72,17,2,8);
 rect(45+x,78,17,2,8);
}
static keypic()
{
 int x;
 x=frame%16;
 disc(46+x,66,18,10);
 disc(46+x,66,9,1);
 rect(62+x,61,50,10,11);
 rect(92+x,70,8,11,10);
 rect(105+x,70,7,16,10);
}
/* R02 chapter order. Letters select the six actors in row-major order. */
static char *cast[]={
 "RDQHPB","DPQRHP","QDRHPB","DHRQPB","BBBQPR","QDRHPB","DRDHPB",
 "QRPHDQ","QPQHRD","RQBHPD","HTRQPD","QRQHPD","DRQHPB","QRPHDQ",
 "RRRQPQ","HTRDPB","BHBQPD","QTHDRP","KBHPRD","QRPHDQ","HDRBPQ","QRPHDQ","DPQHRB"};
static char *words[]={
 "WRBG","ICONET","ON AIR",
 "PRESSURE","STEADY","FLOW OK",
 "ONE","THOUSAND","READINGS",
 "COFFEE","ON THE","CLOCK",
 "COPY 1","COPY 2","COPY 3",
 "HOW MUCH","ROOM","REMAINS?",
 "WHO","CHECKED","THE METER?",
 "BUFFER","OVER","FLOW!",
 "FORTY","MORE","ALARMS",
 "NIGHT","SHIFT","KNOWN",
 "TAP","TAP","BEEP!",
 "999","+ 1","= SPACE",
 "IS THE","SYSTEM","STABLE?",
 "BUFFER","OVER","FLOW!",
 "ONE","MORE","READING",
 "HAND","BESIDE","THE PANEL",
 "WRITE","THE","LIMIT",
 "CAPACITY","CONSULT","OPERATOR",
 "BACKUP","AND","READBACK",
 "BUFFER","OVER","FLOW!",
 "IS","IT","FIXED?",
 "NEW","READING","!",
 "WRBG","MONITOR","ONLINE"};
static char *question[]={"THE PIPE","SAYS","WHO?"};
static char *self[]={"THE METER","CHECKED","ITSELF"};
static char *ask[]={"ASK","THE LATE","SHIFT"};
static char *check[]={"CHECK","PERSON","+ GAUGE"};
static char *blue[]={"UNUSUALLY","BLUE","!"};
static char *again[]={"PLEASE","RESTART","!"};
static char *read[]={"READ","THE","PAGE"};
static draw(t)
int t;
{
 int i,j,x,y,a,m,c,d;
 char *s;
 frame=t/STRIDE;
#ifdef GROOVE
 dynamics();
#endif
 scene=0;
 while(t>=cuts[scene+1]) ++scene;
 age=t-cuts[scene];
 m=0;
 for(i=0;i<STRIDE && i<=t;++i) m|=hits[t-i];
 beat=(m&48)!=0;
 bass=(m&8)!=0;
 step=(wave[(frame+tile*3)&15]+6)/3;
 if(m&(1<<tile)) step=5;
 blink=((frame+tile*9)%23)==0;
 alarm=scene==7 || scene==8 || scene==13 || scene==17 || scene==19;
 accent=alarm?(beat?11:9):((m&195)?7:3);
 if(scene==3 && t>=479) accent=14;
 rect(0,0,160,120,0);
 for(i=0;i<12;++i) {
  x=(i*53+tile*29+frame)%160;
  y=3+(i*37+tile*13)%72;
  rect(x,y,2,2,i==step?5:2);
 }
 for(i=0;i<10;++i) {
  x=i*16;
  y=65-(i*37+tile*11)%21;
  rect(x,y,15,87-y,1);
  rect(x+2,y+2,4,3,(m&(1<<(i%8)))?11:2);
  rect(x+8,y+2,4,3,2);
 }
 pipe();
#ifdef GROOVE
 rays();
#endif
 a=cast[scene][tile];
 if(scene==19 && t>=2924) a="HBDRPQ"[tile];
#ifdef GROOVE
 /* Keep the lead and story cues. Give the harmony group an adjacent
    lower stage when the backing part enters. */
 if(tile==(cast[scene][4]=='H'?5:4) && scene!=14 &&
   (harmony[frame]>2 || (frame && harmony[frame-1]>2) ||
   (frame<825 && harmony[frame+1]>2))) a='V';
 if(a=='V') trio();
#endif
 if(a=='D') dial();
 if(a=='Q') stack();
 if(a=='P') horn();
 if(a=='H') human();
 if(a=='R') robot();
 if(a=='B') book();
#ifdef GROOVE
 if(a=='H') mic(101,69-low/3);
 if(a=='P') mic(102,77-kick/3);
 if(a=='R') {
  rect(19,50,9,28,0);rect(132,50,9,28,0);
  for(i=0;i<6;++i) {
   rect(20,74-i*4,7,3,i*3<voice?7:2);
   rect(133,74-i*4,7,3,i*3<low?11:2);
  }
 }
#endif
 if(a=='K') keypic();
 if(a=='T') hand();
 if(scene==14) {
  for(i=0;i<7;++i) text((i*23+tile*18)%151,(frame*6+i*13)%98,i&1?"1":"0",i&1?9:7,2);
 }
 if(tile<3) {
  s=words[scene*3+tile];
  if(scene==6 && t>=714) s=self[tile];
  if(scene==3 && t>=479) s=blue[tile];
  if(scene==12 && t>=1427) s=again[tile];
  if(scene==15 && t>=1946) s=ask[tile];
  if((scene==8 && t>=953)||(scene==13 && t>=1638)||(scene==19 && t>=2820)) s=question[tile];
  if(scene==19 && t>=2869) s=read[tile];
  if(scene==19 && t>=2924) s=check[tile];
  title(s,tile==1?5:accent);
 } else {
  for(i=0;i<5;++i) {
   x=10+i*32;
#ifdef GROOVE
   y=16+wave[(i*3+frame)&15]-(i==0?kick:(i==1?voice:(i==2?low:brass)))/2;
#else
   y=10+wave[(i*3+frame)&15];
#endif
   c=(m&(1<<((i+tile)%8)))?11:2;
   rect(x,y+6,6,4,c);
   rect(x+4,y,2,7,c);
   rect(x+6,y,4,3,c);
  }
 }
 for(i=0;i<20;++i) {
  d=(frame+i+20*tile)&15;
#ifdef GROOVE
  y=112+wave[d]*(3+low)/15-kick/5;
  if(kick>8 && (i+frame)%3==0) rect(i*8+2,y-5,3,3,5);
#else
  y=109+wave[d]/2;
#endif
  rect(i*8,y,8,120-y,2);
#ifdef GROOVE
  rect(i*8,y,8,2,kick>9?5:(low>7?7:3));
#else
  rect(i*8,y,8,2,3);
#endif
  if((i+frame)%5==0) rect(i*8,y+5,5,1,5);
 }
 if(tile>=3) {
  j=(unsigned)t*10U/23-(tile-3)*480;
  if(j>0) rect(0,118,j/3,2,11);
 }
}
