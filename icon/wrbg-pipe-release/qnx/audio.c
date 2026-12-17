/* Three native wavetable voices share the ICON2 DAC and its DMA clock. */
#include <stdio.h>
#include "control.h"
#include "score.h"
#include "voice.h"

static struct transport tx;
static unsigned char score[SCORE_TICKS];
#include "synth.h"
#include "kit.h"

#define SLOT 625
#define VOICE_SLOT 400
#define RING 8
#define WORDS (RING*SLOT)
static unsigned char bass[SCORE_TICKS], harmony[SCORE_TICKS];

static unsigned tail_seg, kit_seg;
static unsigned alarm_seg, ring_seg, origin, produced, last_seen;
static unsigned lead_phase,bass_phase,harmony_phase;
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

/* Render one oscillator into layer, with a 4 ms ramp at note edges. */
static oscillator(pitches,wave,phase,tick,first)
unsigned char *pitches;
int *wave,first;
unsigned *phase,tick;
{
 unsigned p,inc,i,n,left,right;
 n=pitches[tick];
 p=*phase;
 inc=step_hz[n];
 left=0;
 right=SLOT;
 if (first || !tick || pitches[tick-1]!=n) {
  p=0;
  left=32;
  for (i=0;i<left;++i) { block[i]+=(wave[p>>8]/32)*i; p+=inc; }
 }
 if (tick+1==SCORE_TICKS || pitches[tick+1]!=n) right-=32;
 p=tone_mix(block+left,wave,p,inc,right-left);
 for (i=right;i<SLOT;++i) { block[i]+=(wave[p>>8]/32)*(SLOT-1-i); p+=inc; }
 *phase=p;
}

/* Four articulatory frames per slot. Each contains a periodic carrier
 * shape, MIDI pitch, voiced gain, noise colour and unvoiced gain. */
static unsigned robot_frames[2], robot_waves, robot_noise, title_seg, robot_phase;
static char vowel[256], hiss[256];

static sing(tick)
unsigned tick;
{
 unsigned char frames[20], *f;
 unsigned i,start,len,noise_phase,title_slot;
 title_slot=65535U;
 if (tick>=952 && tick<976) title_slot=tick-952;
 if (tick>=1638 && tick<1663) title_slot=24+tick-1638;
 if (tick>=2820 && tick<2845) title_slot=49+tick-2820;
 memxcpy(my_ds(),frames,robot_frames[tick/1652],(tick%1652)*20,20);
 for (i=0;i<4;++i) {
  f=frames+5*i;
  start=i*156;
  len=(i==3)?157:156;
  if (title_slot!=65535U) {
   memxcpy(my_ds(),vowel,title_seg,title_slot*625U+start,len);
   robot_mix(block+start,vowel,0,256,len,118);
   if (f[2]) robot_phase+=len*step_hz[f[1]];
   continue;
  }
  if (f[2]) {
   memxcpy(my_ds(),vowel,robot_waves,(unsigned)f[0]*256,256);
   robot_phase=robot_mix(block+start,vowel,robot_phase,step_hz[f[1]],len,(unsigned)f[2]);
  }
  if (f[4]) {
   memxcpy(my_ds(),hiss,robot_noise,(unsigned)f[3]*256,256);
   noise_phase=(tick*97+i*53)<<8;
   robot_mix(block+start,hiss,noise_phase,256,len,(unsigned)f[4]);
  }
 }
}

static render_slot(tick)
unsigned tick;
{
 unsigned offset;
 unsigned char beat;

 memset(block,0,sizeof(block));
 if (tick<SCORE_TICKS && !tx.muted) {
  if (tick>=ALARM_START && tick<ALARM_START+40+VOICE2_BYTES/sizeof(block)) {
   if (tick<ALARM_START+40)
    memxcpy(my_ds(),block,alarm_seg,(tick-ALARM_START)*sizeof(block),sizeof(block));
   else
    memxcpy(my_ds(),block,tail_seg,(tick-ALARM_START-40)*sizeof(block),sizeof(block));
  } else {
   memxcpy(my_ds(),&beat,kit_seg,KIT_BYTES+tick,1);
   if (beat && beat<KIT_BYTES/sizeof(block))
    memxcpy(my_ds(),block,kit_seg,(unsigned)beat*sizeof(block),sizeof(block));
   if (score[tick]) {
    oscillator(score,(!tick || score[tick-1]!=score[tick])?pick_wave:lead_wave,&lead_phase,tick,tick==origin && !running);
   }
   if (harmony[tick]) {
    oscillator(harmony,(!tick || harmony[tick-1]!=harmony[tick])?harmony_wave:guitar_tail,&harmony_phase,tick,tick==origin && !running);
   }
   if (bass[tick]) {
    oscillator(bass,(!tick || bass[tick-1]!=bass[tick])?bass_wave:bass_tail,&bass_phase,tick,tick==origin && !running);
   }
   sing(tick);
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
 robot_phase=lead_phase=bass_phase=harmony_phase=0;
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
  if (score[i] && (score[i]<60 || score[i]>83 || !pitch_hz[score[i]])) score_ok=0;
 score_ok=score_ok && load_exact("/pipe/bass",bass,SCORE_TICKS) && load_exact("/pipe/harmony",harmony,SCORE_TICKS) && load_bank("/pipe/voice1",&alarm_seg,50000U) && load_bank("/pipe/voice2",&tail_seg,VOICE2_BYTES);
 score_ok=score_ok && load_bank("/pipe/kit",&kit_seg,KIT_BYTES+SCORE_TICKS);
 score_ok=score_ok && load_bank("/pipe/rframes1",&robot_frames[0],33040U)
  && load_bank("/pipe/rframes2",&robot_frames[1],33040U)
  && load_bank("/pipe/rwaves",&robot_waves,49152U)
  && load_bank("/pipe/rnoise",&robot_noise,16384U)
  && load_bank("/pipe/title",&title_seg,46250U);
 ring_seg=alloc_segment(WORDS/4);
 score_ok=score_ok && ring_seg;
 for (i=0;i<SCORE_TICKS && score_ok;++i)
  if (harmony[i]>59 || (harmony[i] && harmony[i]<48) || bass[i]>47 || (bass[i] && bass[i]<36)) score_ok=0;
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
 for (i=0;i<2;++i) if (robot_frames[i]) free_segment(robot_frames[i]);
 if (title_seg) free_segment(title_seg);
 if (robot_noise) free_segment(robot_noise);
 if (robot_waves) free_segment(robot_waves);
 if (ring_seg) free_segment(ring_seg);
 if (kit_seg) free_segment(kit_seg);
 if (tail_seg) free_segment(tail_seg);
 if (alarm_seg) free_segment(alarm_seg);
 if (from>0) reply(owner,&tx,sizeof(tx));
 set_timer(0,1,2);
 exit(0);
}
