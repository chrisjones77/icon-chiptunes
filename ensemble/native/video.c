/* Native QNX 2 procedural stage. No stored animation frames. */
#include <stdio.h>
#include "font.h"
#include "cues.h"
#define STRIDE 4
#define FRAMES 826
#define SLOT 320
#define RING 32
#define WORDS 10240
#define RUNNING 1
#define TICKS 3304
#define DISPLAY 0xF700
#define HEADER 0xF708
static int part,running,block[SLOT],tile;
static unsigned ring_seg,screen_seg,console_seg,console_mode,other;
static unsigned flips,late;
/* display.h only needs one blank row during setup. */
static unsigned char canvas[160];
static unsigned movie_palette[]={0x2100,0x5320,0x8530,0xCB70,0xFED0,0xFFFF,0xAD20,0x9F60,0x5590,0x67F0,0x3BF0,0x7EF0,0xC5F0,0xF790,0xF640,0x4210};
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

#include "scene.h"
static show()
{
 int e;
 unsigned origin,offset,swap,goal,now;

 ring_seg=alloc_segment(WORDS/4);
 other=alloc_segment(2402);
 if(!ring_seg || !other) return 41;
 if(!screen_open()) return 42;
 memxcpy(other,0,my_ds(),movie_palette,32);
 draw(0);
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
   if(flips<FRAMES) draw(goal);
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

 file=fopen(argv[1],"w");
 if(!file) return 1;
 fprintf(file,"VIDEO %d frames=%u probes=%d rtt=%d goal=%d late=%u error=%d\n",tile+26,flips,tx.probes,tx.rtt,tx.goal,late,err);
 fclose(file);
 return err;
}
