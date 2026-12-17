/* Standalone SCADA chiptune performance, native Quantum C / QNX 2. */
#include <stdio.h>
#include "control.h"
#include "font.h"
#include "score.h"

#define DISPLAY 0xF700
#define HEADER 0xF708
#define BLUE 0
#define INK 1
#define GREEN 2
#define WHITE 3

static unsigned screen_seg, console_seg, console_mode;
static unsigned char canvas[38400U];
static struct transport view;
static int child, control_fault, cue, cursor=35, moves, actions;

static pixel(x,y,c)
int x,y,c;
{
 unsigned char *p;
 int shift;
 p=canvas+(unsigned)y*160+x/2;
 shift=(x&1)*4;
 *p=(*p & ~(15<<shift)) | (c<<shift);
}

static box(x,y,w,h,c)
int x,y,w,h,c;
{
 int i,j,end;
 unsigned char *p;
 for (j=y;j<y+h;++j) {
  i=x;
  end=x+w;
  while (i<end && (i&1)) pixel(i++,j,c);
  p=canvas+(unsigned)j*160+i/2;
  while (i+2<=end) { *p++=c*17; i+=2; }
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
 start=(unsigned)top*160;
 memxcpy(screen_seg+2,start,my_ds(),canvas+start,(unsigned)height*160);
}

/* F708 addresses a 16-word BGR palette followed by packed pixel pairs. */
static screen_open()
{
 static unsigned palette[16] = {
  0x4320,0x2110,0xAF50,0xFFF0,0x8760,0xCC80,0xCA30,0x28E0,
  0x48A0,0x5CE0,0x47F0,0xC760,0xDEA0,0x69D0,0xB620,0x7550
 };
 if (machine_kind()!=3) return 0;
 console_mode=io_in(DISPLAY)&0x3f;
 if ((console_mode&7)!=0) return 0;
 console_seg=in_word(HEADER);
 screen_seg=alloc_segment(2402);
 if (!screen_seg) return 0;
 memxcpy(screen_seg,0,my_ds(),palette,32);
 memset(canvas,0,sizeof(canvas));
 rows(0,240);
 out_word(HEADER,screen_seg);
 io_out(DISPLAY,0x25);
 return 1;
}

static screen_close()
{
 io_out(DISPLAY,0);
 out_word(HEADER,console_seg);
 io_out(DISPLAY,console_mode);
 free_segment(screen_seg);
}

/* Pixel discs stay inside the panel bounds at every animation phase. */
static disc(x,y,r,c)
int x,y,r,c;
{
 int a,b;
 for (b=-r;b<=r;++b)
  for (a=-r;a<=r;++a)
   if (a*a+b*b<=r*r) pixel(x+a,y+b,c);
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
 memset(canvas,0,sizeof(canvas));
 label(10,9,"WASI RIVER BLUEGRASS",GREEN,1);
 label(208,9,"ROBOT / DAC",WHITE,1);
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
 box(16,85,281,14,4);
 box(16,87,281,10,6);
 for (i=0;i<12;++i) {
  x=21+(i*23+phase*3)%268;
  box(x,90,6,4,view.state==RUNNING?12:4);
 }
 /* Bolted flanges, a cast valve body and a turning handwheel. */
 for (i=0;i<4;++i) {
  x=27+i*84;
  box(x,82,5,20,4);
  box(x+1,83,3,2,5);
  box(x+1,98,3,2,5);
 }
 box(100,82,23,19,8);
 box(102,84,19,15,13);
 disc(112,90,10,7);
 disc(112,90,7,INK);
 for (i=-6;i<=6;++i) {
  if (phase&2) {
   pixel(112+i,90+i,7); pixel(112+i,90-i,7);
  } else {
   pixel(112+i,90,7); pixel(112,90+i,7);
  }
 }
 disc(112,90,2,9);
 level=alarm?9:(view.pitch?2+(view.pitch+phase)%8:1);
 for (i=0;i<9;++i) box(151+8*i,104,6,8,i<level?(i<6?2:(i<8?9:10)):4);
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
 box(22,144,9,10,8);
 box(53,144,9,10,8);
 box(26,149,32,22,13);
 box(29,153,8,5,WHITE);
 box(46,153,8,5,WHITE);
 box(36,159,11,7,INK);
 box(39,164,3,4+mouth*3,WHITE);
 box(43,164,3,4+mouth*3,WHITE);
 disc(78,164,9,8);
 disc(78,164,7,3);
 disc(78,164,5,9);
 for (light=0;light<23;++light) {
  box(81+light,164-light/3,1,4,8);
  pixel(81+light,165-light/3,3);
 }
 box(101,155,6,5,13);
 box(81+pick,157+pick,4,5,13);
 label(113,156,"PICK",WHITE,1);
 /* Postbot lights its panel during the spoken alarm. */
 box(164,143,144,31,INK);
 light=view.position>=ALARM_START && view.position<ALARM_END;
 box(174,145,29,26,5);
 box(176,147,25,22,14);
 box(180,151,6,4,GREEN);
 box(191,151,6,4,GREEN);
 box(181,159,16,3+light*5,light?10:12);
 label(216,147,light?"POSTBOT / DAC":"POSTBOT / DAC",WHITE,1);
 label(216,160,view.muted?"MUTED":(light?"SPOKEN ALARM":"FULL BAND"),GREEN,1);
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
 set_timer(1,1,cmd==INIT?1200:160);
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

main(argc,argv)
int argc;
char **argv;
{
 FILE *receipt;
 int key,i,last_x,new_x,joined,drawn_cue,drawn_cursor,drawn_state,drawn_mute;
 unsigned last_draw,last_words,now;
 if (machine_kind()!=3) { puts("ICON2 workstation required"); return 1; }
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
   rows(65,55);
   rows(143,31);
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
 receipt=stdout;
 if (argc==2) receipt=fopen(argv[1],"w");
 if (!receipt) return 1;
 fprintf(receipt,"ICON2 mode=5 colours=16 ticks=%u/%u passes=%u notes=%u underruns=%u late_polls=%u gap=%u\n",
  view.position,SCORE_TICKS,view.passes,view.tones,view.underruns,view.missed,view.gap);
 fprintf(receipt,"PIPE alarms=%d joined=%d faults=%d control=%d\n",
  view.alarms,joined,view.faults,control_fault);
 fprintf(receipt,"PIPE play=%u/%u mute=%u seek=%u reset=%u ball=%d action=%d\n",
  view.pauses,view.resumes,view.mutes,view.seeks,view.restarts,moves,actions);
 if (receipt!=stdout) fclose(receipt);
 return !(joined && !view.faults && !control_fault);
}
