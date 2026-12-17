/* Standalone SCADA chiptune performance, native Quantum C / QNX 2. */
#include <stdio.h>
#include "control.h"
#include "font.h"
#include "score.h"

#define PORTB 0xF983
#define BLUE 0
#define INK 1
#define GREEN 2
#define WHITE 3

static unsigned screen_seg, saved_seg, console_mode, console_colours;
static unsigned char canvas[19200];
static struct transport view;
static int child, control_fault, cue, cursor=35, moves, actions;

static pixel(x,y,c)
int x,y,c;
{
 unsigned char *p;
 int shift;
 p=canvas+y*80+x/4;
 shift=(x&3)*2;
 *p=(*p & ~(3<<shift)) | (c<<shift);
}

static box(x,y,w,h,c)
int x,y,w,h,c;
{
 int i,j,end;
 unsigned char *p;
 for (j=y;j<y+h;++j) {
  i=x;
  end=x+w;
  while (i<end && (i&3)) pixel(i++,j,c);
  p=canvas+j*80+i/4;
  while (i+4<=end) { *p++=c*85; i+=4; }
  while (i<end) pixel(i++,j,c);
 }
}

static label(x,y,s,c,scale)
int x,y,c,scale;
char *s;
{
 int k,a,b;
 while (*s && x+5*scale<=312) {
  for (k=0;glyph_keys[k] && glyph_keys[k]!=*s;++k) ;
  if (glyph_keys[k])
   for (b=0;b<7;++b)
    for (a=0;a<5;++a)
     if (glyphs[k][b] & (16>>a)) {
      if (scale==1) pixel(x+a,y+b,c);
      else box(x+a*scale,y+b*scale,scale,scale,c);
     }
  x+=6*scale;
  ++s;
 }
}

static rows(top,height)
int top,height;
{
 unsigned start;
 start=top*80;
 memxcpy(screen_seg,start,my_ds(),canvas+start,height*80);
}

static screen_open()
{
 unsigned pair[2];
 memxcpy(my_ds(),pair,0,0x180,4);
 memxcpy(my_ds(),&screen_seg,pair[1],pair[0]+0x62,2);
 console_mode=io_in(PORTB)&5;
 if (screen_seg<0x800 || console_mode!=5) return 0;
 saved_seg=alloc_segment(1200);
 if (!saved_seg) return 0;
 console_colours=nv_read(11);
 memxcpy(saved_seg,0,screen_seg,0,19200);
 io_out(PORTB,io_in(PORTB)&~4);
 io_out(0xF900,4);
 io_out(0xF902,0);
 io_out(0xF904,10);
 io_out(0xF906,15);
 return 1;
}

static screen_close()
{
 int i;
 memxcpy(screen_seg,0,saved_seg,0,19200);
 free_segment(saved_seg);
 for (i=0;i<4;++i) io_out(0xF900+i*2,(console_colours>>(i*4))&15);
 io_out(PORTB,(io_in(PORTB)&~5)|console_mode);
}

static panel(x,y,w,h,title)
int x,y,w,h;
char *title;
{
 box(x,y,w,h,WHITE);
 box(x+1,y+1,w-2,h-2,INK);
 box(x+1,y+1,w-2,13,BLUE);
 label(x+6,y+4,title,WHITE,1);
}

static draw_shell()
{
 memset(canvas,0,19200);
 label(10,9,"WASI RIVER BLUEGRASS",GREEN,1);
 label(208,9,"BASS FILLS / QNX",WHITE,1);
 label(10,22,"THE PIPE SAYS WHO?",WHITE,2);
 box(8,42,304,2,GREEN);
 panel(8,49,304,73,"RIVER PLANT / SIGNAL PATH");
 panel(8,128,146,49,"CONTROL ROOM");
 panel(160,128,152,49,"PERFORMANCE");
 box(8,181,304,1,GREEN);
 label(14,230,"SPACE PLAY  R RESTART  B MUTE  [ ] CUES  Q EXIT",WHITE,1);
 rows(0,240);
}

static draw_signal()
{
 int i,x,level,phase,alarm;
 phase=view.position/2;
 alarm=view.position>=ALARM_START && view.position<ALARM_END;
 box(12,65,296,55,INK);
 label(17,68,"INLET",WHITE,1);
 label(95,68,"VALVE",WHITE,1);
 label(155,68,"QUEUE",WHITE,1);
 label(241,68,"OUTLET",WHITE,1);
 box(16,85,281,14,WHITE);
 box(16,87,281,10,BLUE);
 for (i=0;i<12;++i) {
  x=21+(i*23+phase*3)%268;
  box(x,90,6,4,view.state==RUNNING?GREEN:WHITE);
 }
 box(96,82,30,20,WHITE);
 box(99,84,24,16,INK);
 if ((phase/2)&1) box(102,89,18,5,GREEN);
 else box(108,85,6,14,GREEN);
 level=alarm?9:(view.pitch?2+(view.pitch+phase)%8:1);
 for (i=0;i<9;++i) box(151+8*i,104,6,8,i<level?GREEN:BLUE);
 label(17,104,"FLOW",GREEN,1);
 label(229,104,alarm?"CAPACITY!":"READBACK",WHITE,1);
}

static draw_cast()
{
 int pick,mouth,light,active;
 active=view.state==RUNNING && view.pitch && !view.muted;
 pick=active && ((view.position/2)&1)?5:0;
 mouth=active && (view.pitch<65 || pick);
 box(12,143,138,31,INK);
 /* Beaver with squared ears and buck teeth, playing a banjo on the beat. */
 box(22,144,9,10,WHITE);
 box(53,144,9,10,WHITE);
 box(26,149,32,22,GREEN);
 box(29,153,8,5,WHITE);
 box(46,153,8,5,WHITE);
 box(36,159,11,7,INK);
 box(39,164,3,4+mouth*3,WHITE);
 box(43,164,3,4+mouth*3,WHITE);
 box(68,160,21,13,BLUE);
 box(72,157,13,17,WHITE);
 box(75,160,7,10,GREEN);
 box(83,161,24,3,WHITE);
 box(99,157+pick,6,5,GREEN);
 label(113,156,"PICK",WHITE,1);
 /* Postbot lights its panel during the spoken alarm. */
 box(164,143,144,31,INK);
 light=view.position>=ALARM_START && view.position<ALARM_END;
 box(174,145,29,26,WHITE);
 box(176,147,25,22,BLUE);
 box(180,151,6,4,GREEN);
 box(191,151,6,4,GREEN);
 box(181,159,16,3+light*5,light?GREEN:WHITE);
 label(216,147,light?"POSTBOT / LPC":"POSTBOT / MIDI",WHITE,1);
 label(216,160,view.muted?"MUTED":(light?"SPOKEN ALARM":"MONO SPEAKER"),GREEN,1);
}

static draw_words()
{
 char clock[18];
 unsigned seconds, progress;
 seconds=view.position/20;
 progress=(unsigned)(300L*view.position/SCORE_TICKS);
 sprintf(clock,"%u:%02u / 2:45",seconds/60,seconds%60);
 box(8,184,304,22,BLUE);
 label(14,185,cue_scene[cue],GREEN,1);
 label(234,185,clock,WHITE,1);
 label(14,196,cue_line[cue],WHITE,1);
 box(8,207,304,3,INK);
 if (progress) box(10,208,progress,1,GREEN);
}

static draw_controls()
{
 int i, x, selected;
 char *names[5];
 names[0]=view.state==RUNNING?"PAUSE":"PLAY";
 names[1]="RESTART";
 names[2]=view.muted?"UNMUTE":"MUTE";
 names[3]="< CUE";
 names[4]="CUE >";
 box(8,214,304,13,BLUE);
 for (i=0;i<5;++i) {
  x=8+i*61;
  selected=cursor>=x && cursor<x+61;
  box(x,214,58,13,selected?GREEN:INK);
  label(x+6,217,names[i],selected?INK:WHITE,1);
 }
}

static command(cmd,arg)
int cmd,arg;
{
 struct transport request;
 int result;
 memset(&request,0,sizeof(request));
 request.command=cmd;
 request.target=arg;
 set_timer(1,1,160);
 result=send(child,&request,&view,sizeof(view));
 set_timer(4,1,0);
 if (result!=child) {
  control_fault=1;
  return 0;
 }
 cue=0;
 while (cue+1<CUE_COUNT && cue_tick[cue+1]<=view.position) ++cue;
 return 1;
}

static key_command(key)
int key;
{
 int button;
 if (key==128 || key==141 || key==251 || key==253) {
  button=(cursor-8)/61;
  ++actions;
  if (button==0) key=' ';
  if (button==1) key='r';
  if (button==2) key='b';
  if (button==3) key='[';
  if (button==4) key=']';
 }
 if (key==' ' || key=='p' || key=='P') command(PLAY,0);
 if (key=='r' || key=='R') command(RESTART,0);
 if (key=='b' || key=='B') command(MUTE,0);
 if (key=='[' && cue>0) command(SEEK,cue-1);
 if (key==']' && cue+1<CUE_COUNT) command(SEEK,cue+1);
}

main()
{
 int key,i,last_x,new_x,joined,drawn_cue,drawn_cursor,drawn_state,drawn_mute;
 unsigned last_draw,last_words,now;
 set_priority(8);
 child=fork();
 if (child==0) audio_task();
 if (child<0) {
  printf("PIPE start failed: fork\n");
  return 1;
 }
 if (!command(INIT,0) || !view.available || !screen_open()) {
  command(STOP,0);
  wait();
  printf("PIPE start failed: available=%d faults=%d control=%d\n",
   view.available,view.faults,control_fault);
  return 1;
 }
 track_start();
 last_x=track_x();
 draw_shell();
 draw_controls();
 rows(214,13);
 command(PLAY,0);
 last_draw=last_words=(unsigned)get_ticks()-30;
 drawn_cue=drawn_state=drawn_cursor=drawn_mute=-1;
 while (!control_fault) {
  new_x=track_x();
  if (new_x!=last_x) {
   cursor+=new_x-last_x;
   if (cursor<8) cursor=8;
   if (cursor>311) cursor=311;
   last_x=new_x;
   ++moves;
  }
  key=0;
  for (i=0;i<8 && char_waiting(stdin)>0;++i) {
   key=getchar()&255;
   if (key=='q' || key=='Q') break;
   key_command(key);
  }
  if (key=='q' || key=='Q' || !command(STATUS,0)) break;
  now=(unsigned)get_ticks();
  if (drawn_cue!=cue || drawn_state!=view.state || drawn_mute!=view.muted ||
      ((unsigned)(now-last_draw)>=3 && view.state==RUNNING)) {
   draw_signal();
   draw_cast();
   rows(65,109);
   last_draw=now;
  }
  if (drawn_cue!=cue || (unsigned)(now-last_words)>=10) {
   draw_words();
   rows(184,26);
   last_words=now;
  }
  if (drawn_cursor!=cursor || drawn_state!=view.state || drawn_mute!=view.muted) {
   draw_controls();
   rows(214,13);
  }
  drawn_cue=cue;
  drawn_cursor=cursor;
  drawn_state=view.state;
  drawn_mute=view.muted;
  set_timer(0,1,1);
 }
 track_stop();
 command(STOP,0);
 set_timer(1,1,100);
 joined=wait()==child;
 set_timer(4,1,0);
 screen_close();
 printf("PIPE ticks=%u/%u passes=%u notes=%u missed=%u gap=%u\n",
  view.position,SCORE_TICKS,view.passes,view.tones,view.missed,view.gap);
 printf("PIPE alarms=%d frames=%d joined=%d speech=%d faults=%d control=%d\n",
  view.alarms,view.lpc_sent,joined,view.speech_join,view.faults,control_fault);
 printf("PIPE play=%u/%u mute=%u seek=%u reset=%u ball=%d action=%d\n",
  view.pauses,view.resumes,view.mutes,view.seeks,view.restarts,moves,actions);
 return !(joined && !view.faults && !control_fault);
}
