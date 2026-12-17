/* Audio task. Only this task owns timer 1 and the speaker interrupt vector. */
#include <stdio.h>
#include "control.h"
#include "score.h"
#include "alarm.h"

static struct transport tx;
static unsigned char score[SCORE_TICKS], alarm[ALARM_FRAMES*12];
static int voice_present, voice_busy, voice_admin, voice_armed;
static unsigned voice_pos, held_pitch, guard;
static struct {int command,count;unsigned char raw[480];} voice_msg,voice_reply;

#include "speech.h"

static unsigned saved_vector[2], timer_count;
static unsigned char timer_isr[38] = {
 0x50,0x52,0x53,0xe8,0,0,0x5b,
 0x2e,0x80,0x77,31,1,0x2e,0x8a,0x47,31,0x0c,6,
 0xba,0x87,0xf9,0xee,0xb8,8,0,0xba,0x22,0xff,0xef,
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
  out_word(0xFF5E,0x4000);
  io_out(0xF987,6);
  timer_count=0;
  return;
 }
 count=(unsigned)(894886L/hz);
 if (count==timer_count) return;
 out_word(0xFF5E,0x4000);
 out_word(0xFF58,0);
 out_word(0xFF5A,count);
 out_word(0xFF5E,0xE001);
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

static alarm_cancel()
{
 if (!voice_busy) return;
 speech_reset=1;
 speech_done=0;
 voice_busy=0;
 guard=7;
}

static alarm_service(now)
unsigned now;
{
 static unsigned onset;
 unsigned count;
 int completed;
 speech_poll();
 if (guard && !speech_reset) --guard;
 if (tx.state==RUNNING && tx.position==ALARM_START && voice_armed) {
  voice_armed=0;
  if (voice_present && !tx.muted && !guard && !voice_busy) {
   voice_busy=1;
   voice_pos=0;
   onset=now;
   ++tx.alarms;
  }
 }
 if (!voice_busy) return;
 if ((unsigned)(now-onset)>100) {
  alarm_cancel();
  ++tx.faults;
  return;
 }
 count=ALARM_FRAMES-voice_pos;
 if (count>40) count=40;
 if (!count && (unsigned)(now-onset)<(ALARM_FRAMES+1)/2+7) return;
 if (!speech_inflight && !speech_done && !speech_reset) {
  voice_msg.command=1;
  voice_msg.count=count;
  if (count) memcpy(voice_msg.raw,alarm+12*voice_pos,12*count);
 }
 completed=speech_transfer();
 if (completed<0) {
  alarm_cancel();
  ++tx.faults;
 } else if (completed>0 && count && voice_reply.command!=1) {
  voice_pos+=count;
  tx.lpc_sent+=count;
 } else if (completed>0 && !count && voice_reply.command==3) {
  voice_busy=0;
  guard=7;
 }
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
 voice_admin=speech_tid(19);
 voice_present=voice_admin>0 && load_exact("/pipe/alarm",alarm,ALARM_FRAMES*12);
 voice_armed=1;
 tx.available=score_ok;
 tx.faults=!score_ok || !voice_present;
 tx.state=READY;
 if (score_ok) {
  speaker_open();
  speech_start();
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
  if (score_ok) alarm_service(now);
  if (tx.state==RUNNING) {
   tx.pitch=score[tx.position];
   if (tx.pitch && tx.pitch!=held_pitch) ++tx.tones;
   held_pitch=tx.pitch;
   speaker(tx.muted || voice_busy || speech_reset || guard ? 0 : pitch_hz[tx.pitch]);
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
  speech_close();
 }
 tx.speech_join=speech_joined;
 tx.faults+=speech_worker_fault;
 if (from>0) reply(owner,&tx,sizeof(tx));
 set_timer(0,1,2);
 exit(0);
}
