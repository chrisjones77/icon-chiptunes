/* Stream companded Suno samples through the ICON2 DAC and its DMA clock. */
#include <stdio.h>
#include "control.h"
#include "score.h"


static struct transport tx;
static unsigned char score[SCORE_TICKS];
#include "synth.h"

#define SLOT 625
#define VOICE_SLOT 400
#define RING 24
#define WORDS (RING*SLOT)
static unsigned char packed[2500];
static FILE *music;


static unsigned ring_seg, origin, produced, last_seen;
static unsigned next_tick;
static int running, block[SLOT];

static load_exact(path, data, length)
char *path;
unsigned char *data;
unsigned length;
{
 FILE *f;
 int ok;
 f=fopen(path,"r");
 if (!f) return 0;
 ok=fread(data,1,length,f)==length && getc(f)==EOF;
 fclose(f);
 return ok;
}

/* Input blocks last 200 ms. Each signed PCM word feeds the DAC directly. */
static render_slot(tick)
unsigned tick;
{
 unsigned offset,i;
 unsigned char *src;
 memset(block,0,sizeof(block));
 if (tick<SCORE_TICKS && !tx.muted) {
  if (tick==next_tick) {
   if (fread(packed,1,2500,music)!=2500) {
    memset(packed,128,2500);
    ++tx.faults;
   }
   next_tick+=4;
  }
  src=packed+(tick+4-next_tick)*SLOT;
  for (i=0;i<SLOT;++i) block[i]=expand[src[i]];
 }
 offset=((tick-origin)%RING)*sizeof(block);
 memxcpy(ring_seg,offset,my_ds(),block,sizeof(block));
 memxcpy(ring_seg,offset+WORDS*2,my_ds(),block,sizeof(block));
}

static silence()
{
 if (!running) return;
 io_out(0xF7E0,8);
 out_word(0xF6CA,4);
 out_word(0xF7E8,0);
 running=0;
}

/* The two adjacent copies contain identical samples. Rewind DMA by one
 * ring after it enters the mirror, before its terminal count is reached. */
static arm(offset)
unsigned offset;
{
 long address;
 address=(long)ring_seg*16L+(long)offset*2L;
 out_word(0xF6C0,(unsigned)address);
 out_word(0xF6C2,(unsigned)(address>>16));
 out_word(0xF6C8,WORDS*2-offset);
 out_word(0xF6CA,0x76A7);
}

static start_stream()
{
 origin=produced=last_seen=tx.position;
 next_tick=origin;
 if (!tx.muted && fseek(music,(long)origin*625L,0)!=0) ++tx.faults;
 while (produced<origin+4) render_slot(produced++);
 io_out(0xF7E2,19);
 io_out(0xF7E4,79);
 io_out(0xF7E6,47);
 out_word(0xF6C4,0xF7E8);
 out_word(0xF6C6,0);
 arm(0);
 io_out(0xF7E0,9);
 running=1;
}

static service()
{
 unsigned offset,position;
 if (tx.state!=RUNNING) { silence(); return; }
 if (!running) start_stream();
 offset=WORDS*2-in_word(0xF6C8);
 if (offset>=WORDS) {
  out_word(0xF6CA,4);
  offset=WORDS-in_word(0xF6C8);
  arm(offset);
  origin+=RING;
 }
 position=origin+offset/SLOT;
 if (position>=produced) { ++tx.underruns; ++tx.faults; }
 while (last_seen<=position && last_seen<SCORE_TICKS) {
  if (score[last_seen] && (!last_seen || score[last_seen-1]!=score[last_seen])) ++tx.tones;
  ++last_seen;
 }
 if (position>=SCORE_TICKS) {
  silence();
  tx.state=COMPLETE;
  ++tx.passes;
  tx.position=SCORE_TICKS;
  tx.pitch=0;
  return;
 }
 tx.position=position;
 tx.pitch=score[position]&127;
 while (produced<position+16) render_slot(produced++);
}

static transport_command()
{
 if (tx.command==PLAY) {
  if (tx.state==COMPLETE) tx.position=0;
  if (tx.state==RUNNING) {
   tx.state=PAUSED;
   ++tx.pauses;
   silence();
  } else {
   if (tx.state==PAUSED) ++tx.resumes;

   tx.state=RUNNING;
  }
 } else if (tx.command==MUTE) {
  tx.muted=!tx.muted;
  ++tx.mutes;
  silence();
 } else if (tx.command==RESTART || tx.command==SEEK) {
  silence();
  tx.position=0;
  if (tx.command==RESTART) {
   ++tx.restarts;
   tx.state=RUNNING;
  } else if (tx.target>=0 && tx.target<CUE_COUNT) {
   ++tx.seeks;
   tx.position=cue_tick[tx.target];
   if (tx.state==COMPLETE) tx.state=PAUSED;
  }

 }
}

audio_task()
{
 int owner, from, score_ok;
 struct transport request;
 unsigned now, previous, gap, contact, i;
 set_priority(7);
 owner=receive(0,&request,sizeof(request));
 score_ok=load_exact("/qsb/score",score,SCORE_TICKS);
 music=fopen("/qsb/music","r");
 score_ok=score_ok && music;
 ring_seg=alloc_segment(WORDS/4);
 score_ok=score_ok && ring_seg;
 for (i=0;i<SCORE_TICKS && score_ok;++i)
  if ((score[i]&127)>=104) score_ok=0;
 tx.available=score_ok;
 tx.faults=!score_ok;
 tx.state=READY;
 reply(owner,&tx,sizeof(tx));
 previous=contact=(unsigned)get_ticks();
 for (;;) {
  now=(unsigned)get_ticks();
  gap=now-previous;
  previous=now;
  if (gap>tx.gap) tx.gap=gap;
  if (gap>1 && tx.state==RUNNING) tx.missed+=gap-1;
  if ((unsigned)(now-contact)>400) break;
  from=creceive(owner,&request,sizeof(request));
  if (from>0) {
   contact=now;
   tx.command=request.command;
   tx.target=request.target;
   if (tx.command==STOP) break;
   if (score_ok) transport_command();

   reply(from,&tx,sizeof(tx));
  }
  if (score_ok) service();
  set_timer(0,1,1);
 }
 silence();
 if (music) fclose(music);
 if (ring_seg) free_segment(ring_seg);
 if (from>0) reply(owner,&tx,sizeof(tx));
 set_timer(0,1,2);
 exit(0);
}
