/* Audio task. Only this task owns timer 1 and the speaker interrupt vector. */
#include <stdio.h>
#include "control.h"
#include "score.h"
#include "alarm.h"

static struct transport tx;
static unsigned char score[SCORE_TICKS];
static unsigned held_pitch, alarm_seg;
static int voice_busy, voice_armed;

static unsigned saved_vector[2], timer_count;
static unsigned char timer_isr[38] = {
 0x50,0x52,0x53,0xe8,0,0,0x5b,
 0x2e,0x80,0x77,31,16,0x2e,0x8a,0x47,31,0x0c,8,
 0xba,0xe0,0xf7,0xee,0xb8,8,0,0xba,0x22,0xf6,0xef,
 0x5b,0x5a,0x58,0xcf,0,0,0,0,0
};

static speaker_open()
{
 unsigned local_vector[2];
 memxcpy(my_ds(),saved_vector,0,0x48,4);
 local_vector[0]=(unsigned)timer_isr;
 local_vector[1]=my_ds();
 irq_disable();
 memxcpy(0,0x48,my_ds(),local_vector,4);
 irq_enable();
}

static speaker(hz)
unsigned hz;
{
 unsigned count;
 if (!hz) {
  if (!timer_count) return;
  out_word(0xF65E,0x4000);
  io_out(0xF7E0,8);
  timer_count=0;
  return;
 }
 count=(unsigned)(894886L/hz);
 if (count==timer_count) return;
 out_word(0xF65E,0x4000);
 out_word(0xF658,0);
 out_word(0xF65A,count);
 out_word(0xF65E,0xE001);
 timer_count=count;
}

static speaker_close()
{
 speaker(0);
 irq_disable();
 memxcpy(0,0x48,my_ds(),saved_vector,4);
 irq_enable();
}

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

static alarm_cancel()
{
 if (!voice_busy) return;
 io_out(0xF7E0,8);
 out_word(0xF6CA,4);
 out_word(0xF7E8,0);
 voice_busy=0;
}

static alarm_service()
{
 if (voice_busy && !in_word(0xF6C8)) alarm_cancel();
 if (tx.state!=RUNNING || tx.position!=ALARM_START || !voice_armed) return;
 voice_armed=0;
 if (tx.muted) return;
 speaker(0);
 io_out(0xF7E2,19);
 io_out(0xF7E4,124);
 io_out(0xF7E6,74);
 out_word(0xF6C0,alarm_seg<<4);
 out_word(0xF6C2,alarm_seg>>12);
 out_word(0xF6C4,0xF7E8);
 out_word(0xF6C6,0);
 out_word(0xF6C8,ALARM_BYTES/2);
 out_word(0xF6CA,0x76A7);
 io_out(0xF7E0,9);
 voice_busy=1;
 ++tx.alarms;
}

static transport_command()
{
 if (tx.command==PLAY) {
  if (tx.state==COMPLETE) tx.position=0;
  if (tx.state==RUNNING) {
   tx.state=PAUSED;
   ++tx.pauses;
   alarm_cancel();
  } else {
   if (tx.state==PAUSED) ++tx.resumes;
   if (!tx.position) voice_armed=1;
   tx.state=RUNNING;
  }
 } else if (tx.command==MUTE) {
  tx.muted=!tx.muted;
  ++tx.mutes;
  if (tx.muted) alarm_cancel();
 } else if (tx.command==RESTART || tx.command==SEEK) {
  alarm_cancel();
  tx.position=0;
  if (tx.command==RESTART) {
   ++tx.restarts;
   tx.state=RUNNING;
  } else if (tx.target>=0 && tx.target<CUE_COUNT) {
   ++tx.seeks;
   tx.position=cue_tick[tx.target];
   if (tx.state==COMPLETE) tx.state=PAUSED;
  }
  voice_armed=tx.position<=ALARM_START;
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
 score_ok=score_ok && load_alarm();
 voice_armed=1;
 tx.available=score_ok;
 tx.faults=!score_ok;
 tx.state=READY;
 if (score_ok) {
  speaker_open();

 }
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
   if (tx.state!=RUNNING || tx.muted) speaker(0);
   reply(from,&tx,sizeof(tx));
  }
  if (score_ok) alarm_service();
  if (tx.state==RUNNING) {
   tx.pitch=score[tx.position];
   if (tx.pitch && tx.pitch!=held_pitch) ++tx.tones;
   held_pitch=tx.pitch;
   speaker(tx.muted || voice_busy ? 0 : pitch_hz[tx.pitch]);
   if (++tx.position==SCORE_TICKS) {
    tx.state=COMPLETE;
    ++tx.passes;
   }
  } else {
   speaker(0);
   tx.pitch=0;
   held_pitch=0;
  }
  set_timer(0,1,1);
 }
 if (score_ok) {
  speaker_close();
  alarm_cancel();
 }
 if (alarm_seg) free_segment(alarm_seg);
 if (from>0) reply(owner,&tx,sizeof(tx));
 set_timer(0,1,2);
 exit(0);
}
