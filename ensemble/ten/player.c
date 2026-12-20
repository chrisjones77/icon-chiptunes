/* One ICON2 per stem. Native Quantum C, QNX 2. */
#include <stdio.h>
#include "font.h"
#include "steps.h"
#define SLOT 320
#define RING 32
#define WORDS 10240
#define RUNNING 1
#define TICKS 3304
#define DISPLAY 0xF700
#define HEADER 0xF708
static int part,running,block[SLOT],trace[SLOT],ink;
static unsigned bank[8],ring_seg,origin,produced,position;
static unsigned screen_seg,console_seg,console_mode;
static unsigned char canvas[32000],code[129];
static unsigned movie_palette[]={8448,12816,56640U,61408U,25904,38736U,43360U,23792,13408,36464U,30448,55008U,59200U,31440,17440,17216};
static int colors[]={9,11,2,7,10,13,12,9,11,2};
static int ids[]={24,16,17,18,19,20,21,22,23,25};
static char *roles[]={"VOCALS","BACKING VOX","SYNTH","KEYBOARD","BRASS","BASS","DRUMS","PERCUSSION","GUITAR","FX"};
static struct { int state,probes,goal,rtt; } tx;
#include "graphics.h"

static int levels[1024];
static decode(t)
unsigned t;
{
 int j,p;
 p=0;
 memxcpy(my_ds(),code,bank[t/448],(t%448)*128,128);
 for (j=0;j<8;++j)
  p=decode40(code+16*j+1,block+j*40,levels+(code[16*j]&127)*8,(code[16*j]&128)?-1:0,p);
}
#include "sampler.h"
static render_slot(t)
unsigned t;
{
 unsigned offset;
 if (t<TICKS && part>=2) perform(t);
 else if (t<TICKS) decode(t);
 else memset(block,0,sizeof(block));
#ifdef TESTPULSE
 if (t%200==0 || t==3300) {
  memset(block,0,sizeof(block));
  memset(block,126,64);
 }
#endif
 offset=(t%RING)*sizeof(block);
 memxcpy(ring_seg,offset,my_ds(),block,sizeof(block));
 memxcpy(ring_seg,offset+WORDS*2,my_ds(),block,sizeof(block));
}
static prime()
{
 while (produced<28) render_slot(produced++);
 io_out(0xF7E2,24);
 io_out(0xF7E4,124);
 io_out(0xF7E6,47);
 out_word(0xF6C4,0xF7E8);
 out_word(0xF6C6,0);
}
#include "sync.h"

static panel()
{
 char title[28];
 ink=colors[part];
 sprintf(title,"%d",ids[part]);
 box(0,0,320,44,ink);
 label(10,12,title,0,3);
 box(58,4,258,36,1);
 label(68,12,roles[part],3,3);
 rows(0,44);
 box(0,105,320,1,ink);
 rows(105,1);
 box(0,199,320,41,1);
 label(12,211,"ICON2",ink,2);
 label(127,211,"ARCNET",3,2);
 box(232,209,70,18,ink);
 label(238,214,"QNX  2.05",0,1);
 rows(199,41);
}
static int heights[80];
static scope()
{
 int i,a,b,h,x,y,peak,paint;
 unsigned offset;
 offset=(position%RING)*sizeof(block);
 memxcpy(my_ds(),trace,ring_seg,offset,sizeof(block));

 peak=0;
 paint=ink*4369;
 for (i=0;i<320;i+=4) {
  a=trace[i]; b=trace[i+1];
  if(a<0) a=-a;
  if(b<0) b=-b;
  if(a>peak) peak=a;
  if(b>peak) peak=b;
  h=((unsigned)a+(unsigned)b)/640U;
  if(h>54) h=54;
  y=heights[i/4];
  if(h<y) {
   vertical(screen_seg+2,(105-y)*160+i/2,0,y-h);
   vertical(screen_seg+2,(106+h)*160+i/2,0,y-h);
  }
  if(h>y) {
   vertical(screen_seg+2,(105-h)*160+i/2,paint,h-y);
   vertical(screen_seg+2,(106+y)*160+i/2,paint,h-y);
  }
  heights[i/4]=h;
 }
 for (i=0;i<32;++i) {
  x=i*10;
  y=(peak>i*680?(i>27?10:ink):1)*4369;
  vertical(screen_seg+2,27040+x/2,y,15);
  vertical(screen_seg+2,27042+x/2,y,15);
 }

}
static start()
{
 int i,err;
 char path[20];
 ring_seg=alloc_segment(WORDS/4);
 if (!ring_seg) return 41;
 for(i=0;i<(part<2?8:6);++i) {
  if(part>=2) sprintf(path,"/pipe/m%d%d",part,i);
  else sprintf(path,"/pipe/s%d%d",part,i);
  if (!load_bank(path,&bank[i],part>=2?(i==5?24576U:51200U):(i==7?21504U:57344U))) return 50+i;
 }
 if(!screen_open()) return 42;
 panel();
 if (!part) {
  while ((getchar()&255)!=' ') ;
 }
 err=ensemble();
 if(err) return err;
 return 0;
}
main(argc,argv)
int argc;
char **argv;
{
 unsigned offset,draw,now,old;
 int err,i,late;
 FILE *f;
 if(argc!=3 || argv[2][0]<'0' || argv[2][0]>'9') return 1;
 part=argv[2][0]-'0';
 for(i=0;i<1024;++i) levels[i]=step[i/8]*((i%8)*2-7);
 set_priority(7);
 late=0;
 draw=65535U;
 err=start();
 old=get_ticks();
 while(!err && running) {
  offset=WORDS*2-in_word(0xF6C8);
  if(offset>=WORDS) {
   rewind_ring();
   offset=WORDS*2-in_word(0xF6C8);
   origin+=RING;
  }
  position=origin+offset/SLOT;
  if(position>=TICKS) {position=TICKS;break;}
  if(badscore) {err=62;break;}
  if(position>=produced) {err=61;break;}
  while(produced<position+28) render_slot(produced++);
  if(draw!=position/2) {scope();draw=position/2;}
  now=get_ticks();
  if((unsigned)(now-old)>1) ++late;
  old=now;
  if (position+28==produced && offset%SLOT<30) set_timer(0,1,1);
 }
 io_out(0xF7E0,8);
 out_word(0xF6CA,4);
 out_word(0xF7E8,0);
 if(screen_seg) screen_close();
 for(i=0;i<8;++i) if(bank[i]) free_segment(bank[i]);
 if(ring_seg) free_segment(ring_seg);
 f=fopen(argv[1],"w");
 if(!f) return 1;
 fprintf(f,"NODE %d ticks=%u probes=%d rtt=%d goal=%d notes=%u late=%d error=%d\n",ids[part],position,tx.probes,tx.rtt,tx.goal,attacks,late,err);
 fclose(f);
 return err;
}
