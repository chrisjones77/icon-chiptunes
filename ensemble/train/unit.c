/* QNX 2 / ICON2 Video: each unit has exactly two ARCNET publishers.
   The two diagnostic pages follow the displayed 2402-paragraph page. */
#include <stdio.h>
#include "font.h"
#include "link.h"
#define DISPLAY 0xF700
#define HEADER 0xF708
static unsigned screen_seg,console_seg,console_mode,other;
static unsigned char canvas[38400U];
static unsigned movie_palette[]={0x2100,0x5320,0x8530,0xCB70,0xFED0,0xFFFF,0xAD20,0x9F60,0x5590,0x67F0,0x3BF0,0x7EF0,0xC5F0,0xF790,0xF640,0x4210};
#include "display.h"
#include "brush.h"
static char *names[]={"INTAKE","AERATION","PUMPING","CLARIFIER","UV OUTFALL"};
static char *pairs[]={"VOX + BACK","SYN + KEYS","BRASS + BASS","DRUM + PERC","GUITAR + FX"};
static int sources[]={24,16,17,18,19,20,21,22,23,25};
static int colors[]={3,7,11,12,13};
static int u,f,v[2],p,ink,rx[2],hist[2][64],hi[2],phase;
static unsigned bank[2];
static digits(x,y,n,c,z)
int x,y,n,c,z;
{
 int i,j,a,m;
 i=n>=100?100:(n>=10?10:1);
 while(i) {
  for(j=0;j<7;++j) {
   m=glyphs[26+n/i%10][j];
   for(a=0;a<5;++a) if(m&(16>>a)) rect(x+a*z,y+j*z,z,z,c);
  }
  i/=10;
  x+=6*z;
 }
}
static duct(x)
int x;
{
 rect(x,52,27,13,2);
 rect(x,54,27,2,4);
 rect(x,57,27,5,1);
 rect(x+(phase%18),58,7,3,ink);
}
static tank()
{
 int j,i,h,y,a,x,z,d;
 if(f<0) {
 rect(0,0,160,120,0);
 rect(0,0,160,19,ink);
 digits(3,3,u+32,0,2);
 text(33,3,names[u],0,2);
 for(i=0;i<16;++i) rect(i*10,22,1,72,1);
 text(6,98,pairs[u],4,1);
 if(u==2) {rect(49,86,62,6,3);rect(25,49,110,19,2);disc(80,57,33,4);}
 else rect(24,27,112,u==3?42:65,3);
 return;
 }
 duct(0);duct(133);
 if(u==2) {
  disc(80,57,30,1);
  for(i=0;i<16;++i) {
   a=(phase+i)&15;
   x=wave[(a+4)&15];y=wave[a];
   if(!(i&1)) for(j=3;j<13;++j)
    rect(78+x*j/3,55+y*j/3,5,5,11);
   rect(79+x*5,56+y*5,3,3,i*6<p?9:2);
  }
  disc(80,57,10,8);disc(80,57,6,11);
 } else {
  rect(27,30,106,34,0);
  h=61-p/4;
  for(i=0;i<27;++i) {
   x=27+4*i;
   y=h+wave[(i+phase)&15]/3;
   z=89;
   if(u==3) {
    z=66+(53-abs(x-80))/2;
    rect(x,z,i==26?2:4,3,3);
   }
   rect(x,y,i==26?2:4,z-y,2);
   rect(x,y,i==26?2:4,2,ink);
  }
  if(!u) {
   for(j=0;j<5;++j) for(i=0;i<14;++i)
    rect(61+j*8-i,31+i*4,4,4,4);
   for(i=0;i<5+p/6;++i) rect(29+(i*7+phase)%22,64+i*11%20,3,2,11);
  }
  if(u==1) {
   rect(30,84,100,3,4);
   for(i=0;i<8+p/2;++i) {
    y=82-((phase*3+i*13)%(82-h));
    x=34+(i*37%92)+wave[(i+phase)&15]/2;
    rect(x,y,2,3,i&1?5:7);
   }
  }
  if(u==3) {
   rect(78,27,4,58,4);
   d=wave[phase&15];
   for(i=-14;i<=14;++i) rect(78+d*i/2,84-abs(i),4,2,ink);
   for(i=0;i<6+p/5;++i) rect(39+(i*13)%80,59+(i+phase)%10,2,2,10);
   rect(70,24,20,7,12);
  }
  if(u==4) for(i=0;i<6;++i) {
   x=36+i*16;
   rect(x-2,33,10,53,14);
   rect(x,35,6,49,13);
   rect(x+1,37,4,45,p>i*15?5:2);
   rect(x,36+(phase+i*4)%43,6,3,5);
  }
 }
#ifdef GROOVE
 /* Two vertical sight glasses reveal the individual source levels. */
 for(i=0;i<2;++i) {
  x=i?142:6;
  rect(x,23,11,27,1);
  h=v[i]/4;
  rect(x+2,47-h,7,h+1,i?5:ink);
  rect(x+1,46-h,9,2,11);
 }
#endif
 rect(124,95,28,14,0);
 digits(125,95,p,ink,2);
 for(i=0;i<30;++i) rect(6+i*5,113,4,4,i*100<30*p?ink:1);
}
static scope()
{
 int i,j,h,x;
 if(f<0) {
  rect(0,0,160,120,0);
  text(5,6,"ARCNET",ink,2);
  digits(90,6,32+u,5,2);
  text(119,6,"RX",ink,2);
  for(i=0;i<2;++i) {
   rect(3,25+i*46,154,42,1);
   digits(6,29+i*46,sources[2*u+i],i?5:ink,1);
  }
  return;
 }
 for(i=0;i<2;++i) {
  rect(6,46+i*46,23,14,1);
  digits(6,46+i*46,v[i],i?5:ink,2);
#ifdef LAB
  for(j=f>3?f-3:0;j<=f;++j) {
#else
  for(j=f?f-1:0;j<=f;++j) {
#endif
   x=32+2*(j%62);
   h=hist[i][j%64]*36/100;
   rect(x,26+46*i,2,39,1);
   rect(x,63+i*46-h,2,h+1,i?4:ink);
   rect(32+2*((j+1)%62),26+46*i,2,39,0);
  }
 }
}
static status()
{
 int i,j,x,y;
 if(f>=0) {
  if(u==2) {
   rect(7,40,22,28,0);rect(58,40,48,28,0);
   digits(7,40,f/300,5,4);
   digits(58,40,(f/5)%60/10,5,4);
   digits(84,40,(f/5)%10,5,4);
   rect(6,99,(unsigned)f*37U/206,7,11);
  }
  if(u==3) {rect(6,48,72,28,0);digits(6,48,f+1,12,4);}
#ifndef GROOVE
  if(u==4) for(i=0;i<2;++i)
   for(j=0;j<22;++j) rect(38+j*5,50+i*32,4,16,hi[i]>j*4?13:1);
#endif
  return;
 }
 rect(0,0,160,120,0);
 rect(0,0,160,2,ink);
 if(!u) {
  text(6,10,"WRBG / ICONET",3,1);
  text(6,30,"THE PIPE",5,3);
  text(6,61,"SAYS WHO?",7,3);
#ifdef LAB
  text(6,100,"31 ICON2  +  1 LEXICON",3,1);
#else
  text(6,100,"21 ICON2  +  1 LEXICON",3,1);
#endif
 } else if(u==1) {
  text(6,9,"BANDLEADER",7,2);
#ifdef LAB
  text(6,29,"24",5,3);
  text(54,30,"QNX / ARCNET",4,1);
  for(i=0;i<32;++i) {
   x=4+(i%8)*19;y=57+(i/8)*15;
   rect(x,y,17,13,i==0?5:(i==9?11:(i>=17?3:7)));
   digits(x+3,y+3,i?15+i:1,0,1);
  }
#else
  text(6,34,"24",5,4);
  text(66,37,"QNX",7,2);
  text(66,54,"ARCNET",4,2);
  for(i=0;i<21;++i) {
   x=5+(i%7)*22;y=74+(i/7)*14;
   rect(x,y,20,12,i==8?11:(i>=16?3:7));
   digits(x+4,y+2,16+i,0,1);
  }
#endif
 } else if(u==2) {
  text(6,9,"SONG CLOCK",ink,2);

  text(32,40,":",ink,4);


  text(6,80,"SCORE  /  165 SEC",4,1);
  rect(6,99,148,7,1);
 } else if(u==3) {
  text(6,9,"CLARIFIER",12,2);
  text(6,31,"MESSAGE PAIRS",5,1);

  text(6,89,"QNX SEND / REPLY",4,1);
  text(6,102,"21 + 22  TO  35",5,1);
 } else {
  text(6,9,"OUTFALL",13,2);
#ifdef GROOVE
  text(6,30,"LIVE + PEAKS",4,1);
#else
  text(6,30,"LINK PEAKS",4,1);
#endif
  for(i=0;i<2;++i) {
   digits(6,50+i*32,sources[8+i],5,2);
   for(j=0;j<22;++j) rect(38+j*5,50+i*32,4,16,hi[i]>j*4?13:1);
  }
 }
}
#ifdef LAB
#include "station.h"
#else
static prepare(i)
int i;
{
 f=-1;
 other=bank[i];tank();
 other+=2402;scope();
 other+=2402;status();
}
static draw()
{
 unsigned base;
 int i;
 base=bank[f&1];
 p=(v[0]+v[1]+1)/2;
 phase=(phase+1+p/24)%4320;
 for(i=0;i<2;++i) {
  hist[i][f%64]=v[i];
  if(hi[i]<v[i]) hi[i]=v[i];
 }
 other=base;tank();
 other=base+2402;scope();
 other=base+4804;status();
 out_word(HEADER,base);
}
static run()
{
 int i,j,id,side;
 int pending[2][16];
 struct reading m;
 for(i=0;i<2;++i) {
  bank[i]=alloc_segment(7206);
  if(!bank[i]) return 41;
  for(j=0;j<3;++j) memxcpy(bank[i]+2402*j,0,my_ds(),movie_palette,32);
 }
 for(i=0;i<2;++i) prepare(i);
 if(!screen_open()) return 42;
 service[5]='0'+u;
 if(!name_attach(service,32+u)) return 43;
 for(f=0;f<826;++f) {
  /* A faster publisher may already be a block ahead when the other
     circuit is scheduled. Pair by sequence, never by arrival order. */
  while(rx[0]<=f || rx[1]<=f) {
   id=receive(0,&m,sizeof(m));
   if(!id || id==-1 || m.magic!=2176 || m.part<2*u || m.part>2*u+1 ||
      m.value<0 || m.value>99) return 44;
   side=m.part&1;
   if(m.seq!=rx[side] || m.seq>=f+16) return 45;
   pending[side][m.seq%16]=m.value;
   tally(side,m.seq,m.value);
   ++rx[side];
   reply(id,&m,sizeof(m));
  }
  v[0]=pending[0][f%16];
  v[1]=pending[1][f%16];
  draw();
 }
 return 0;
}
#endif
main(argc,argv)
int argc;
char **argv;
{
 int err,i;
 FILE *file;
 if(argc!=3 || argv[2][0]<'0' || argv[2][0]>'4') return 1;
 u=argv[2][0]-'0';
#ifdef LAB
 if(argv[2][1]<'0'||argv[2][1]>'2') return 2;
 view=argv[2][1]-'0';
#endif
 ink=colors[u];
 set_priority(7);
 err=run();
 set_timer(0,1,15);
 if(screen_seg) screen_close();
 for(i=0;i<2;++i) if(bank[i]) free_segment(bank[i]);
 file=fopen(argv[1],"w");
 if(!file) return 1;
#ifdef LAB
 u+=5*view;
#endif
 fprintf(file,"UNIT %d pairs=%d rx=%d,%d checks=%u,%u error=%d\n",32+u,f,rx[0],rx[1],digest[0],digest[1],err);
 fclose(file);
 return err;
}
