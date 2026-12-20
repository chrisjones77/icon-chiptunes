/* Native QNX 2 wall player. Each board sees just its own tile banks. */
#include <stdio.h>
#include "tiles.h"
#define SLOT 320
#define RING 32
#define WORDS 10240
#define RUNNING 1
#define TICKS 3304
#define DISPLAY 0xF700
#define HEADER 0xF708
static int part,running,block[SLOT],tile,bankno;
static unsigned ring_seg,screen_seg,console_seg,console_mode,other;
static unsigned banks[12],cursor,flips,late;
static unsigned char canvas[38400U];
static unsigned movie_palette[]={8448,12816,56640U,61408U,25904,38736U,43360U,23792,13408,36464U,30448,55008U,59200U,31440,17440,17216};
static struct { int state,probes,goal,rtt; } tx;
#include "display.h"

static prime()
{
 io_out(0xF7E2,24);
 io_out(0xF7E4,124);
 io_out(0xF7E6,47);
 out_word(0xF6C4,0xF7E8);
 out_word(0xF6C6,0);
}
#include "vsync.h"

/* The offscreen page still contains the frame from two updates ago.
   Every delta is relative to exactly that page. */
static decode(page)
unsigned page;
{
 unsigned tag,length;
 if(cursor==sizes[tile][bankno]) {++bankno;cursor=0;}
 if(bankno>=12 || !banks[bankno]) return 0;
 memxcpy(my_ds(),&tag,banks[bankno],cursor,2);
 cursor+=2;
 length=tag&32767;
 if(length>sizes[tile][bankno]-cursor) return 0;
 if(length) {
  unpack_frame(banks[bankno],cursor,length,canvas);
  if(tag&32768U) memxcpy(page+2,0,my_ds(),canvas,38400U);
  else patch_frame(page+2,canvas);
 }
 cursor+=length;
 return 1;
}
static show()
{
 int i,e;
 unsigned origin,offset,swap,goal,now;
 char path[24];
 ring_seg=alloc_segment(WORDS/4);
 other=alloc_segment(2402);
 if(!ring_seg || !other) return 41;
 for(i=0;i<12 && sizes[tile][i];++i) {
  sprintf(path,"/pipe/v%d%d",tile,i);
  if(!load_bank(path,&banks[i],sizes[tile][i])) return 50+i;
 }
 if(!screen_open()) return 42;
 memxcpy(other,0,my_ds(),movie_palette,32);
 if(!decode(other)) return 70;
 e=ensemble();
 if(e) return e;
 origin=0;goal=0;
 for(;;) {
  offset=WORDS*2-in_word(0xF6C8);
  if(offset>=WORDS) {
   rewind_ring();
   offset=WORDS*2-in_word(0xF6C8);
   origin+=RING;
  }
  now=origin+offset/SLOT;
  if(now>=TICKS) break;
  if(now>=goal && flips<FRAMES) {
   out_word(HEADER,other);
   swap=screen_seg;
   screen_seg=other;
   other=swap;
   if(now>goal) ++late;
   ++flips;
   goal+=STRIDE;
   if(flips<FRAMES && !decode(other)) return 71;
  }
 }
 return flips==FRAMES?0:72;
}
main(argc,argv)
int argc;
char **argv;
{
 int i,err;
 FILE *file;
 if(argc!=3 || argv[2][0]<'0' || argv[2][0]>'5') return 1;
 tile=argv[2][0]-'0';
 part=10+tile;
 set_priority(7);
 err=show();
 io_out(0xF7E0,8);
 out_word(0xF6CA,4);
 out_word(0xF7E8,0);
 if(screen_seg) screen_close();
 if(other) free_segment(other);
 if(ring_seg) free_segment(ring_seg);
 for(i=0;i<12;++i) if(banks[i]) free_segment(banks[i]);
 file=fopen(argv[1],"w");
 if(!file) return 1;
 fprintf(file,"VIDEO %d frames=%u probes=%d rtt=%d goal=%d late=%u error=%d\n",tile+26,flips,tx.probes,tx.rtt,tx.goal,late,err);
 fclose(file);
 return err;
}
