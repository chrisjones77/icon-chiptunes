/* Three native MIDI sample voices share the ICON2 DAC and its DMA clock. */
#include <stdio.h>
#include "control.h"
#include "score.h"


static struct transport tx;
static unsigned char score[SCORE_TICKS];
#include "synth.h"

#define SLOT 625
#define VOICE_SLOT 400
#define RING 8
#define WORDS (RING*SLOT)
static unsigned char bass[SCORE_TICKS], harmony[SCORE_TICKS];


static unsigned ring_seg, origin, produced, last_seen;
static unsigned samp_seg,keys_seg,low_seg;
static unsigned char gain[SCORE_TICKS],tmp[SLOT];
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

/* Keep the sample outside the Quantum C small data segment. */
static load_bank(path,seg,bytes)
char *path;
unsigned *seg,bytes;
{
 unsigned char block[512];
 unsigned at,count;
 FILE *f;
 *seg=alloc_segment((bytes+15U)/16);
 if (!*seg) return 0;
 f=fopen(path,"r");
 if (!f) return 0;
 for (at=0;at<bytes;at+=count) {
  count=bytes-at;
  if (count>sizeof(block)) count=sizeof(block);
  if (fread(block,1,count,f)!=count) { fclose(f); return 0; }
  memxcpy(*seg,at,my_ds(),block,count);
 }
 fclose(f);
 return 1;
}

/* Each note owns 3750 bytes. High score bit alternates on repeated attacks.
 * Derive age from the score so transport seeks enter the correct sustain. */
static voice(line,bank,idx,loop,tick,g)
unsigned char *line;
unsigned bank,idx,loop,tick,g;
{
 unsigned start,age,off,n,i,base;
 int v;
 start=tick;
 while (start && line[start-1]==line[tick]) --start;
 age=tick-start;
 off=age*SLOT;
 while (off>=3750) off-=loop;
 base=(idx-1)*3750U;
 n=3750-off;
 if (n>SLOT) n=SLOT;
 memxcpy(my_ds(),tmp,bank,base+off,n);
 if (n<SLOT) memxcpy(my_ds(),tmp+n,bank,base+3750-loop,SLOT-n);
 n=SLOT;
 if (tick+1==SCORE_TICKS || line[tick+1]!=line[tick]) n-=96;
 sample_mix(block,tmp,n,g*8);
 for (i=n;i<SLOT;++i) {
  v=tmp[i];
  if (v>127) v-=256;
  v=(v*(int)g*8)/96;
  block[i]+=v*(int)(SLOT-1-i);
 }
}

static render_slot(tick)
unsigned tick;
{
 unsigned offset,p;
 memset(block,0,sizeof(block));
 if (tick<SCORE_TICKS && !tx.muted) {
  p=score[tick]&127;
  if (p) voice(score,samp_seg,samp[p],samploop[p],tick,gain[tick]&15);
  p=harmony[tick]&127;
  if (p) voice(harmony,keys_seg,keys[p],keysloop[p],tick,gain[tick]&15);
  p=bass[tick]&127;
  if (p) voice(bass,low_seg,low[p],lowloop[p],tick,gain[tick]>>4);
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
 while (produced<position+4) render_slot(produced++);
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
 score_ok=score_ok && load_exact("/qsb/bass",bass,SCORE_TICKS) && load_exact("/qsb/harmony",harmony,SCORE_TICKS);
 score_ok=score_ok && load_exact("/qsb/gain",gain,SCORE_TICKS);
 score_ok=score_ok && load_bank("/qsb/samp",&samp_seg,SAMP_BYTES);
 score_ok=score_ok && load_bank("/qsb/keys",&keys_seg,KEYS_BYTES);
 score_ok=score_ok && load_bank("/qsb/low",&low_seg,LOW_BYTES);
 ring_seg=alloc_segment(WORDS/4);
 score_ok=score_ok && ring_seg;
 for (i=0;i<SCORE_TICKS && score_ok;++i)
  if ((score[i]&127)>=104 || (harmony[i]&127)>=65 || (bass[i]&127)>=53 ||
      (score[i] && !samp[score[i]&127]) || (bass[i] && !low[bass[i]&127]) ||
      (harmony[i] && !keys[harmony[i]&127])) score_ok=0;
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
 if (samp_seg) free_segment(samp_seg);
 if (keys_seg) free_segment(keys_seg);
 if (low_seg) free_segment(low_seg);
 if (ring_seg) free_segment(ring_seg);
 if (from>0) reply(owner,&tx,sizeof(tx));
 set_timer(0,1,2);
 exit(0);
}
