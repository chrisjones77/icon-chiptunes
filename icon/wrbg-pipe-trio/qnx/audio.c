/* Three native wavetable voices share the ICON2 DAC and its DMA clock. */
#include <stdio.h>
#include "control.h"
#include "score.h"
#include "alarm.h"

static struct transport tx;
static unsigned char score[SCORE_TICKS];
#include "synth.h"
#define SLOT 400
#define RING 16
#define WORDS (RING*SLOT)
static unsigned char bass[SCORE_TICKS], harmony[SCORE_TICKS];
static unsigned alarm_seg, ring_seg, origin, produced, last_seen;
static unsigned lead_phase,bass_phase,harmony_phase;
static int running, block[SLOT], layer[SLOT];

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
static load_alarm()
{
 unsigned char block[512];
 unsigned at,count;
 FILE *f;
 alarm_seg=alloc_segment((ALARM_BYTES+15U)/16);
 if (!alarm_seg) return 0;
 f=fopen("/pipe/alarm","r");
 if (!f) return 0;
 for (at=0;at<ALARM_BYTES;at+=count) {
  count=ALARM_BYTES-at;
  if (count>sizeof(block)) count=sizeof(block);
  if (fread(block,1,count,f)!=count) { fclose(f); return 0; }
  memxcpy(alarm_seg,at,my_ds(),block,count);
 }
 fclose(f);
 return 1;
}

/* Render one oscillator into layer, with a 4 ms ramp at note edges. */
static oscillator(pitches,wave,phase,tick,first)
unsigned char *pitches;
int *wave,first;
unsigned *phase,tick;
{
 unsigned p,inc,i,n;
 n=pitches[tick];
 if (!n) { memset(layer,0,sizeof(layer)); *phase=0; return; }
 p=*phase;
 inc=step_hz[n];
 if (first || !tick || pitches[tick-1]!=n) p=0;
 for (i=0;i<SLOT;++i) { layer[i]=wave[p>>8]*128; p+=inc; }
 *phase=p;
 if (first || !tick || pitches[tick-1]!=n)
  for (i=0;i<32;++i) layer[i]=(layer[i]/32)*i;
 if (tick+1==SCORE_TICKS || pitches[tick+1]!=n)
  for (i=0;i<32;++i) layer[SLOT-1-i]=(layer[SLOT-1-i]/32)*i;
}

static render_slot(tick)
unsigned tick;
{
 unsigned i,offset,count,voice_at;
 memset(block,0,sizeof(block));
 if (tick<SCORE_TICKS && !tx.muted) {
  if (tick>=ALARM_START && tick<ALARM_START+(ALARM_BYTES/2+SLOT-1)/SLOT) {
   voice_at=(tick-ALARM_START)*SLOT*2;
   count=ALARM_BYTES-voice_at;
   if (count>sizeof(block)) count=sizeof(block);
   memxcpy(my_ds(),block,alarm_seg,voice_at,count);
  } else {
   if (score[tick]) {
    oscillator(score,lead_wave,&lead_phase,tick,tick==origin && !running);
    memcpy(block,layer,sizeof(block));
   }
   if (harmony[tick]) {
    oscillator(harmony,harmony_wave,&harmony_phase,tick,tick==origin && !running);
    for (i=0;i<SLOT;++i) block[i]+=layer[i];
   }
   if (bass[tick]) {
    oscillator(bass,bass_wave,&bass_phase,tick,tick==origin && !running);
    for (i=0;i<SLOT;++i) block[i]+=layer[i];
   }
  }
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
 lead_phase=bass_phase=harmony_phase=0;
 while (produced<origin+4) render_slot(produced++);
 io_out(0xF7E2,19);
 io_out(0xF7E4,124);
 io_out(0xF7E6,74);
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
  if (last_seen==ALARM_START && !tx.muted) ++tx.alarms;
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
 tx.pitch=score[position];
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
 score_ok=load_exact("/pipe/score",score,SCORE_TICKS);
 for (i=0;i<SCORE_TICKS && score_ok;++i)
  if (score[i]>127 || (score[i] && !pitch_hz[score[i]])) score_ok=0;
 score_ok=score_ok && load_exact("/pipe/bass",bass,SCORE_TICKS) && load_exact("/pipe/harmony",harmony,SCORE_TICKS) && load_alarm();
 ring_seg=alloc_segment(WORDS/4);
 score_ok=score_ok && ring_seg;
 for (i=0;i<SCORE_TICKS && score_ok;++i)
  if (harmony[i]>82 || (harmony[i] && harmony[i]<50) || bass[i]>49 || (bass[i] && bass[i]<28)) score_ok=0;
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
 if (ring_seg) free_segment(ring_seg);
 if (alarm_seg) free_segment(alarm_seg);
 if (from>0) reply(owner,&tx,sizeof(tx));
 set_timer(0,1,2);
 exit(0);
}
