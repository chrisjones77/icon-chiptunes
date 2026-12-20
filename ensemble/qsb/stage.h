#include "cues.h"
static int s,t,v[10],night;
static int sin8[]={0,7,10,7,0,-7,-10,-7};
static disk(x,y,r,c)
int x,y,r,c;
{
 int z;
 if(x-r>=ox+80 || x+r<ox || y-r>=oy+60 || y+r<oy)return;
 z=(r*7)/10;
 b(x-r,y-r/2,2*r,r,c);
 b(x-z,y-z,2*z,2*z,c);
 b(x-r/2,y-r,r,2*r,c);
}
static glow(x,y)
int x,y;
{
 int r;
 r=16+v[3];
 disk(x,y,r,9);disk(x,y,15,10);
 b(x-10,y-19,20,39,0);b(x-14,y-15,28,3,0);
 b(x-7,y-10,14,24,11);b(x-3,y+1-v[2]/2,6,10,10);
 b(x-1,0,2,y-17,0);
}
static sky()
{
 int i,x,y,j,h;
 b(ox,0,80,184,night?0:2);
 b(ox,67,80,90,night?1:3);
 b(ox,96,80,70,night?2:13);
 b(ox,118,80,60,night?3:10);
 disk(481,93,48,night?6:11);
 for(i=0;i<8;++i){
  x=ox+(i*37+13)%80;y=(i*43+ox*3/4)%97;
  j=(i+f)%9==0?3:1;
  b(x-j,y,j*2,1,6);b(x,y-j,1,j*2,5);
 }
 for(i=0;i<8;++i){
  x=(i*93+f*2)%744-94;y=19+i%4*17;
  b(x,y,84,3,night?1:4);b(x+21,y-5,42,6,night?1:4);
 }
 for(i=0;i<10;++i){
  x=ox+i*8;
  y=121+sin8[(x/16)%8]+sin8[(x/40)%8];
  b(x,y,8,172-y,2);
  b(x,y,8,3,3);
  h=9+(x*7)%29;
  b(x,163-h,3,h,1);b(x-3,175-h,9,h,1);
 }
 b(ox,162,80,78,1);
}
static house(x,y,z)
int x,y,z;
{
 int i;
 if(x+48*z<ox || x-48*z>=ox+80)return;
 b(x-38*z,y-26*z,76*z,26*z,2);
 b(x+21*z,y-46*z,6*z,20*z,8);
 for(i=0;i<8;++i){
  b(x-(46-i*5)*z,y-(27+2*i)*z,(92-i*10)*z,2*z,0);
  b(x-(46-i*5)*z,y-(27+2*i)*z,5*z,2*z,4);
 }
 b(x-5*z,y-20*z,10*z,20*z,10);
 for(i=-1;i<=1;i+=2){
  b(x+i*21*z-6*z,y-20*z,12*z,11*z,11);
  b(x+i*21*z,y-20*z,z,11*z,8);
  b(x+i*21*z-6*z,y-15*z,12*z,z,8);
  b(x+i*34*z,y-25*z,2*z,25*z,6);
 }
 b(x-42*z,y,84*z,3*z,3);
}
static deck()
{
 int i;
 b(ox,176,80,64,8);
 for(i=0;i<5;++i){
  b(ox,176+i*14,80,2,9);
  b(ox,178+i*14,80,2,15);
  b(ox+(i*23)%80,181+i*14,20,1,9);
 }
}
static wheel(x,y,r)
int x,y,r;
{
 disk(x,y,r,0);disk(x,y,r-4,4);disk(x,y,r-8,1);
 disk(x+sin8[f%8]/2,y+sin8[(f+2)%8]/2,3,11);
}
static road()
{
 int i,x,y;
 house(116,149,2);
 b(ox,169,80,71,8);b(ox,184,80,35,1);
 for(i=0;i<8;++i)b((800+i*80-f*9%80)%640,209,41,2,11);
 if(s==TRAIN){
  for(i=0;i<6;++i){
   x=650-t*10+i*124;
   b(x,110,118,61,i%2?14:3);b(x,107,118,5,0);
   b(x+12,119,94,17,11);
   b(x+39,119,5,17,0);b(x+77,119,5,17,0);
   wheel(x+21,172,14);wheel(x+94,172,14);
  }
  x=650-t*10;b(x-36,131,40,40,0);b(x-26,95,17,43,0);
  for(i=0;i<7;++i)disk(x-18+i*16,85-i*10,9+i,6);
 }else{
  x=s==TRUCK?315:80+t*22;y=152-v[6]/4;
  b(x-112,y-23,168,49,2);b(x+42,y-16,69,42,3);
  b(x-39,y-70,89,56,3);b(x-32,y-63,75,37,6);
  b(x+8,y-63,6,37,2);b(x-112,y-23,168,6,4);
  b(x-110,y+9,218,5,7);b(x+96,y-9,15,11,11);
  b(x-119,y+20,236,7,6);wheel(x-65,180,24);wheel(x+66,180,24);
  for(i=0;i<8;++i)b(x+111+i*19,y-6-i*2,18,6+i*4,10);
 }
}
static strings(x,y,k,z,a)
int x,y,k,z,a;
{
 int i,q,h;
 if(x+65*z<ox || x-26*z>=ox+80)return;
 q=k==2?14:19;
 if(k==2){
  b(x-2*z,y-65*z,5*z,94*z,8);
  b(x,y-64*z,z,90*z,11);
  disk(x,y-16*z,13*z,9);disk(x,y,17*z,10);
  b(x-2*z,y-26*z,5*z,38*z,8);b(x-9*z,y-3*z,2*z,9*z,0);
  b(x+8*z,y-3*z,2*z,9*z,0);
 }else{
  if(k==1 || k==3)disk(x+18*z,y-8*z,14*z,9);
  disk(x,y,q*z,k==0?4:8);disk(x,y,(q-3)*z,k==0?11:10);
  disk(x,y,10*z,k==3?6:k==0?5:8);
  if(k==3)disk(x,y,6*z,2);
  for(i=0;i<12;++i){
   h=y-i*2*z;
   b(x+i*5*z,h-3*z,6*z,7*z,8);
   b(x+i*5*z,h-z,6*z,z,11);
   b(x+i*5*z,h+z,z,3*z,6);
  }
  b(x+55*z,y-28*z,9*z,11*z,9);
  b(x-9*z,y-6*z,2*z,12*z,0);
  b(x-8*z,y,11*z,z,0);
  if(k==1)for(i=0;i<17;++i)b(x+(i+9)*z,y+(i*3-32+a)*z,3*z,3*z,5);
 }
}
static band(x,k)
int x,k;
{
 int y,a,i;
 if(x+66<ox || x-40>=ox+80)return;
 a=v[k==0?2:k==1?0:k==2?5:8];
 y=103-a/3;
 b(x-20,142,39,37,2);b(x-5,151,10,30,0);
 b(x-24,174,21,7,0);b(x+6,174,21,7,0);
 b(x-24,y+15,47,42,k%2?14:3);
 for(i=-1;i<=1;i+=2)disk(x+i*17,y-9,8,8);
 disk(x,y,24,8);b(x-17,y-24,34,14,9);b(x-29,y-12,58,5,10);
 b(x-16,y-17,32,4,k%2?3:14);
 b(x-20,y-4,41,8,0);b(x-16,y-3,7,2,6);b(x+5,y-3,7,2,6);
 disk(x-6,y+10,9,10);disk(x+6,y+10,9,10);
 b(x-5,y+4,10,5,0);b(x-4,y+13,8,6,5);b(x,y+13,1,6,8);
 strings(x-9,149,k,1,a);
 disk(x-24,141+a,7,9);disk(x+33,131-a/3,7,9);
}
static reels(x,k)
int x,k;
{
 int i,j,a,y;
 y=113;
 disk(x,y,82,0);disk(x,y,77,4);disk(x,y,69,k?1:11);
 for(i=0;i<8;++i){
  a=(i+(k?f:0))%8;
  j=x+sin8[a]*(k?4:6);
  disk(j,y+sin8[(a+2)%8]*(k?4:6),k?13:4,k?3:8);
 }
 if(!k)for(i=0;i<11;++i){
  b(x+i*sin8[f%8]/2,y+i*sin8[(f+2)%8]/2,6,6,14);
  b(x-i*3,y-i*2,5,5,0);
 }
 disk(x,y,13,9);disk(x,y,7,11);
}
static draw(n,frame)
int n,frame;
{
 int j,i,x,y,a,k,w;
 f=frame;ox=n%8*80;oy=n/8*60;
 for(j=0;cuts[j+1]<=f;++j);
 t=f-cuts[j];s=scene[j];
 v[0]=bars0[f]&15;v[1]=bars0[f]>>4;v[2]=bars1[f]&15;v[3]=bars1[f]>>4;
 v[4]=bars2[f]&15;v[5]=bars2[f]>>4;v[6]=bars3[f]&15;v[7]=bars3[f]>>4;v[8]=bars4[f];
 night=s>=LANTERN || f>900;
 sky();
 if(s==ROAD || s==TRUCK || s==TRAIN)road();
 else if(s>=BANJO && s<=DOBRO){
  deck();k=s-BANJO;
  x=186+sin8[f%8];y=k==2?155:134;
  strings(x,y,k,k==2?2:4,v[0]);
  for(i=0;i<9;++i){
   a=v[i]*8;
   b(460+i*16,165-a,12,a,3);b(460+i*16,162-a,12,4,11);
  }
  if(k==0)word(455,187,"BANJO",5,11);
  if(k==1)word(440,187,"FIDDLE",5,11);
  if(k==2)word(463,187,"BASS",5,11);
  if(k==3)word(455,187,"DOBRO",5,11);
 }else if(s==REELS || s==CLOCK){
  deck();
  if(s==CLOCK){reels(320,0);house(102,160,2);house(534,160,2);}
  else{
   b(145,35,350,6,6);b(145,182,350,5,11);
   reels(155,1);reels(485,1);
   for(i=0;i<9;++i)b(258+i*14,150-v[i]*6,9,v[i]*6,10);
  }
 }else if(s==COPIES){
  deck();for(i=0;i<4;++i)house(80+160*i,158-v[i],1);
 }else if(s==PINS || s==SEAM || s==WAVE){
  deck();
  if(s!=WAVE)strings(219,134,0,4,0);
  for(i=0;i<10;++i){
   x=ox+i*8;y=110+sin8[(x/8+f)%8]*(2+v[(x/80)]/4);
   b(x,y,8,8,4);b(x,y,8,2,5);
   if(i==5){b(x,y-26,2,28,6);disk(x,y-26,5,10);}
  }
 }else{
  deck();
  if(s==PORCH || s==STARS || s==ENDING || s==RAIN)house(315,171,3);
  if(s==GRID || s==STOMP){
   for(i=0;i<8;++i)b(ox+i*10,176,1,64,4);
   for(i=0;i<6;++i)b(ox,176+i*12,80,1,4);
   if(s==STOMP){b(282,189,76,30,0);disk(320,203,10+v[6]/2,4);}
  }
  if(s==BRIDGE || s==CREEK){
   b(ox,176,80,64,3);b(ox,152,80,6,8);b(ox,150,4,55,8);
   for(i=0;i<7;++i)b(ox+(f*5+i*37)%66,188+i*7,13,2,i%2?6:4);
  }
  if(s==BREATH || s==ENDING || s==DUST){
   b(258,88,9,88,9);b(258,133,72,9,10);b(321,140,8,36,9);
   b(284,113,22,20,6);b(306,117,7,10,4);
   for(i=0;i<5;++i)b(294+sin8[(f+i)%8]/2,104-i*7,5,4,6);
   if(s==ENDING){b(351,174,126,24,0);b(400,168,28,6,8);b(362,184,104,2,9);}
   glow(152,89);glow(500,87);
  }else{
   for(i=0;i<4;++i){
    x=85+150*i;
    if(s==STAGE || s==WINDOW)strings(x-21,149,i,2,0);
    else band(x,i);
   }
   if(s==WINDOW || s==LANTERN){
    for(i=0;i<5;++i){b(i*160-3,0,7,181,8);glow(i*160,54);}
    b(ox,15,80,6,8);
   }
  }
  if(s==PORCH){
   b(ox,6,80,59,0);
   word(59,14,"QUANTIZE SOMETHING BLUE",4,17);
   word(178,48,"WASI RIVER BLUEGRASS  /  5 BIT ICON WALL",1,6);
  }
 }
 if(s==RAIN || s==TRUCK || s==DUST)for(i=0;i<13;++i){
  x=ox+(i*23+f*3)%78;y=oy+(i*19+f*7)%58;
  b(x,y,2,s==DUST?2:8,s==DUST?11:6);
 }
 /* Bottom of the stage is a continuous score meter. */
 b(ox,226,80,14,0);
 for(i=0;i<8;++i){
  j=(n%8+i/3)%9;w=(v[j]*3+3)/4;
  b(ox+i*10,239-w,8,w,3);b(ox+i*10,238-w,8,2,10);
 }
}
