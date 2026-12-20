/* LEXICON console. Four colours, 320 x 240. Each lane reports every
   ten pairs, with a final short report. Rates count source readings. */
#include <stdio.h>
#include "font.h"
#include "relay.h"
static unsigned page,savepage,colours;
static int total,count[5],reports;
static unsigned tick[5];
static box(x,y,w,h,c)
int x,y,w,h,c;
{
 int off;
 off=y*320+x;
 paint(page,off,w,h*2,c*0x5555);
 paint(page,off+80,w,h*2,c*0x5555);
}
static label(x,y,s,c)
int x,y,c;
char *s;
{
 int a,b,k,m;
 while(*s) {
  for(k=0;glyph_keys[k] && glyph_keys[k]!=*s;++k) ;
  if(glyph_keys[k]) for(b=0;b<7;++b) {
   m=glyphs[k][b];
   for(a=0;a<5;++a) if(m&(16>>a)) box(x+a,y+b,1,1,c);
  }
  x+=6;++s;
 }
}
static init()
{
 unsigned pair[2];
 int i;
 char s[12];
 memxcpy(my_ds(),pair,0,0x180,4);
 memxcpy(my_ds(),&page,pair[1],pair[0]+0x62,2);
 if(page<0x800 || (io_in(0xF983)&5)!=5) return 0;
 colours=nv_read(11);
 savepage=alloc_segment(1200);
 if(!savepage) return 0;
 memxcpy(savepage,0,page,0,19200);
 box(0,0,80,60,0);
 io_out(0xF900,0);io_out(0xF902,14);io_out(0xF904,11);io_out(0xF906,15);
 io_out(0xF983,io_in(0xF983)&~4);
 box(0,0,80,9,1);
 label(2,1,"ARCNET TOP",0);label(65,1,"/S",0);
 for(i=0;i<5;++i) {
  sprintf(s,"%d",42+i);
  label(2,11+i*8,s,3);
 }
 label(2,52,"TOTAL",1);
 box(33,51,45,1,1);
 return 1;
}
static finish()
{
 int i;
 memxcpy(page,0,savepage,0,19200);
 for(i=0;i<4;++i) io_out(0xF900+2*i,(colours>>(4*i))&15);
 io_out(0xF983,io_in(0xF983)|5);
 free_segment(savepage);
}
static run()
{
 struct relay m;
 int id,n,y,delta,rate,w;
 unsigned now,dt;
 char s[12];
 if(!name_attach("WRBGTOP",1)) return 51;
 while(reports<415) {
  id=receive(0,&m,sizeof(m));
  n=m.lane;
  if(!id || id==-1 || m.magic!=2701 || n<0 || n>=5) return 52;
  delta=m.last+1-count[n];
  if(delta!=(count[n]==820?6:10)) return 53;
  now=get_ticks();
  reply(id,&m,sizeof(m));
  dt=now-tick[n];tick[n]=now;
  rate=count[n] && dt?(delta*40+dt/2)/dt:0;
  if(rate>99) rate=99;
  count[n]+=delta;total+=delta*2;++reports;
  y=11+n*8;
  w=rate>15?15:rate;
  box(15,y,64,7,0);
  if(w) box(15,y+1,w*3,5,1);
  box(15+(reports%15)*3,y+1,2,5,2);
  sprintf(s,"%d",rate);label(63,y,s,2);
  sprintf(s,"%d",total);
  box(47,52,25,7,0);label(47,52,s,3);
 }
 return 0;
}
main()
{
 FILE *file;
 int err;
 if(!init()) return 1;
 err=run();
 set_timer(0,1,30);
 finish();
 file=fopen("/pipe/r1","w");
 if(!file) return 2;
 fprintf(file,"TOP reports=%d reads=%d error=%d\n",reports,total,err);
 fclose(file);
 return err;
}
