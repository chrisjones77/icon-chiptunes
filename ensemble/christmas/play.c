/* One DAC per station. Native Quantum C, QNX 2. */
#include <stdio.h>
#include "font.h"
#include "pitch.h"
#define U16 unsigned
#define SLOT 320
#define RING 32
#define WORDS 10240
#define RUNNING 1
#define TICKS 3000
#define DISPLAY 0xF700
#define HEADER 0xF708
static int part,running,block[SLOT],trace[SLOT],ink;
static unsigned bank[8],ring_seg,origin,produced,position;
static unsigned screen_seg,console_seg,console_mode;
static unsigned char canvas[17000],code[129];
static unsigned movie_palette[]={8448,12816,56640U,61408U,25904,38736U,43360U,23792,13408,36464U,30448,55008U,59200U,31440,17440,17216};
static int colors[]={9,11,2,7,10,13,12,9,11,2};
static int ids[]={24,16,17,18,19,20,21,22,23,25,26,27};
static struct {int state,probes,goal,rtt;} tx;
#include "graphics.h"
static unsigned sound[3],pages[10],lut[256],extra,front,flips,prev;
static unsigned cue[1500],page[320],startat[320],len[320],meter[1500];
static render_slot(t)
unsigned t;
{
 unsigned offset,j;
 j=t+1-part*250;
 if(j<252)memxcpy(my_ds(),block,sound[j/84],(j%84)*640,640);
 else memset(block,0,sizeof(block));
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

static bankin(f,p)
FILE *f;
unsigned *p;
{
 unsigned sz,off,n;
 if(fread(&sz,1,2,f)!=2||!sz)return 51;
 *p=alloc_segment((sz+15U)/16);
 if(!*p)return 52;
 for(off=0;off<sz;off+=n){
  n=sz-off;if(n>4096)n=4096;
  if(fread(canvas,1,n,f)!=n)return 53;
  memxcpy(*p,off,my_ds(),canvas,n);
 }
 return 0;
}
static prepare()
{
 int j,n,r;
 FILE *f;
 char path[20];
 sprintf(path,"/suno/p%d",part);
 f=fopen(path,"r");
 if(!f)return 50;
 if(fread(cue,1,3000,f)!=3000||fread(meter,1,3000,f)!=3000)return 54;
 if(fread(page,1,640,f)!=640||fread(startat,1,640,f)!=640||fread(len,1,640,f)!=640)return 55;
 if(fread(&n,1,2,f)!=2||n>10)return 56;
 for(j=0;j<3;j++){r=bankin(f,sound+j);if(r)return r;}
 for(j=0;j<n;j++){r=bankin(f,pages+j);if(r)return r;}
 fclose(f);
 for(j=0;j<256;j++)lut[j]=(j&15)*17+((unsigned)j>>4)*4352U;
 return 0;
}
static unsigned pending,ready,missed;
static stage(j)
unsigned j;
{
 unsigned dest;
 dest=front==screen_seg?extra:screen_seg;
 unpack_frame(pages[page[j]],startat[j],len[j],canvas);
 memxcpy(dest,0,my_ds(),canvas,32);
 expand(dest+2,canvas+32,lut);
 pending=dest;ready=j;
}
static scope(k)
unsigned k;
{
 unsigned j;
 j=cue[k];
 if(j!=prev){
  if(!pending||ready!=j){if(k)++missed;stage(j);}
  front=pending;pending=0;
  out_word(HEADER,front);
  prev=j;++flips;
 }
 if(part>=8){
  memset(canvas,0,160);
  memset(canvas,17,meter[k]);
  memxcpy(front+2,37920U,my_ds(),canvas,160);
  memxcpy(front+2,38080U,my_ds(),canvas,160);
 }
}
static start()
{
 int err;
 ring_seg=alloc_segment(WORDS/4);
 if(!ring_seg)return 41;
 extra=alloc_segment(2402);
 if(!extra)return 43;
 err=prepare();if(err)return err;
 if(!screen_open())return 42;
 prev=65535U;front=screen_seg;
 scope(0);
 if(!part)while((getchar()&255)!=' ');
 return ensemble();
}
main(argc,argv)
int argc;
char **argv;
{
 unsigned offset,draw,now,old;
 int err,i,late;
 FILE *f;
 if(argc!=3 || argv[2][0]<'0' || argv[2][0]>'9') return 1;
 part=atoi(argv[2]);if(part<0||part>11)return 1;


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

  if(position>=produced) {err=61;break;}
  while(produced<position+28) render_slot(produced++);
  if(draw!=position/2) {draw=position/2;scope(draw);}
  if(!pending && draw+2<1500 && cue[draw+2]!=prev){stage(cue[draw+2]);continue;}
  now=get_ticks();
  if((unsigned)(now-old)>1) ++late;
  old=now;
  if (position+28==produced && offset%SLOT<30) set_timer(0,1,1);
 }
 io_out(0xF7E0,8);
 out_word(0xF6CA,4);
 out_word(0xF7E8,0);
 if(screen_seg) screen_close();

 if(ring_seg) free_segment(ring_seg);
 f=fopen(argv[1],"w");
 if(!f) return 1;
 fprintf(f,"NODE %d ticks=%u probes=%d rtt=%d goal=%d flips=%u miss=%u error=%d\n",ids[part],position,tx.probes,tx.rtt,tx.goal,flips,missed,err);
 fclose(f);
 return err;
}
