/* Standalone SCADA chiptune performance, native Quantum C / QNX 2. */
#include <stdio.h>
#include "control.h"
#include "font.h"
#include "score.h"
#include "movie.h"

#define DISPLAY 0xF700
#define HEADER 0xF708
#define BLUE 0
#define INK 1
#define GREEN 2
#define WHITE 3

static unsigned screen_seg, console_seg, console_mode;
static unsigned char canvas[28800U];
static struct transport view;
static int child, control_fault, cue, cursor=35, moves, actions;

static pixel(x,y,c)
int x,y,c;
{
 unsigned char *p;
 int shift;
 p=canvas+(unsigned)(y>=199?y-199:y)*160+x/2;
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
  p=canvas+(unsigned)(j>=199?j-199:j)*160+i/2;
  memset(p,c*17,(end-i)/2);
  i+=((end-i)/2)*2;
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
 memxcpy(screen_seg+2,start,my_ds(),canvas+(unsigned)(top>=199?top-199:top)*160,(unsigned)height*160);
}

/* F708 addresses a 16-word BGR palette followed by packed pixel pairs. */
static screen_open()
{
 int y;
 if (machine_kind()!=3) return 0;
 console_mode=io_in(DISPLAY)&0x3f;
 if ((console_mode&7)!=0) return 0;
 console_seg=in_word(HEADER);
 screen_seg=alloc_segment(2402);
 if (!screen_seg) return 0;
 memxcpy(screen_seg,0,my_ds(),movie_palette,32);
 memset(canvas,0,sizeof(canvas));
 for (y=0;y<240;++y) memxcpy(screen_seg+2,(unsigned)y*160,my_ds(),canvas,160);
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

/* Fill the following disk bank between display updates. A seek can refill
   either slot directly while the DAC process continues independently. */
static unsigned banks[2], loaded[2];
static int ids[2]={-1,-1}, shown=-1;
static FILE *files[2];
static unsigned char packet[2048];

static fill_bank(id,complete)
int id,complete;
{
 char path[20];
 unsigned n;
 int slot;
 slot=id&1;
 if (ids[slot]!=id) {
  if (files[slot]) fclose(files[slot]);
  sprintf(path,"/qsb/movie%d",id);
  files[slot]=fopen(path,"r");
  if (!files[slot]) return 0;
  ids[slot]=id;
  loaded[slot]=0;
 }
 while (loaded[slot]<movie_sizes[id]) {
  n=movie_sizes[id]-loaded[slot];
  if (n>sizeof(packet)) n=sizeof(packet);
  if (fread(packet,1,n,files[slot])!=n) return 0;
  memxcpy(banks[slot],loaded[slot],my_ds(),packet,n);
  loaded[slot]+=n;
  if (loaded[slot]==movie_sizes[id]) { fclose(files[slot]); files[slot]=0; }
  if (!complete) break;
 }
 return 1;
}

static load_movie()
{
 banks[0]=alloc_segment(1000);
 banks[1]=alloc_segment(1000);
 return banks[0] && banks[1] && fill_bank(0,1);
}

static draw_movie()
{
 int target,first,i;
 unsigned bitmap;
 target=shown<0?0:shown;
 while (target>0 && movie_tick[target]>view.position) --target;
 while (target+1<MOVIE_FRAMES && movie_tick[target+1]<=view.position) ++target;
 if (target==shown) {
  if (movie_bank[target]+1<MOVIE_BANKS && !fill_bank(movie_bank[target]+1,0)) control_fault=1;
  return;
 }
 first=target;
 while (first && first!=shown+1 && !movie_key[first]) --first;
 bitmap=screen_seg+2+180;
 for (i=first;i<=target;++i) {
  if (!fill_bank(movie_bank[i],1)) { control_fault=1; return; }
  unpack_frame(banks[movie_bank[i]&1],movie_off[i],movie_len[i],canvas);
  if (movie_key[i]) memxcpy(bitmap,0,my_ds(),canvas,28800U);
  else patch_frame(bitmap,canvas);
 }
 shown=target;
 if (movie_bank[target]+1<MOVIE_BANKS && !fill_bank(movie_bank[target]+1,0)) control_fault=1;
}

static draw_shell()
{
 label(9,5,"QUANTIZE SOMETHING BLUE",GREEN,1);
 label(229,5,"ICON2 / DAC",WHITE,1);
 rows(0,16);
 label(10,231,"SPACE PLAY  R RESTART  B MUTE  [ ] CUES  Q EXIT",WHITE,1);
 rows(228,12);
}

static draw_words(changed)
int changed;
{
 char clock[18];
 unsigned seconds;
 seconds=view.position/20;
 sprintf(clock,"%u:%02u / 3:36",seconds/60,seconds%60);
 if (changed) {
  box(0,199,235,14,BLUE);
  label(9,202,"CHIPTUNE INSTRUMENTAL REMIX",GREEN,1);
 }
 box(234,199,86,14,BLUE);
 label(235,202,clock,WHITE,1);
 if (changed) rows(199,14);
 else {
  int j;
  for (j=3;j<10;++j) memxcpy(screen_seg+2,(unsigned)(199+j)*160+117,my_ds(),canvas+j*160+117,43);
 }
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
 box(0,214,320,13,BLUE);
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
  printf("QSB start failed: fork\n");
  return 1;
 }
 if (!command(INIT,0) || !view.available || !load_movie() || !screen_open()) {
  command(STOP,0);
  wait();
  printf("QSB start failed: available=%d faults=%d control=%d\n",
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
  draw_movie();
  if (drawn_cue!=cue || last_words!=view.position/20) {
   draw_words(drawn_cue!=cue);
   last_words=view.position/20;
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
 for (i=0;i<2;++i) if (banks[i]) free_segment(banks[i]);
 receipt=stdout;
 if (argc==2) receipt=fopen(argv[1],"w");
 if (!receipt) return 1;
 fprintf(receipt,"ICON2 mode=5 colours=16 ticks=%u/%u passes=%u notes=%u underruns=%u late_polls=%u gap=%u\n",
  view.position,SCORE_TICKS,view.passes,view.tones,view.underruns,view.missed,view.gap);
 fprintf(receipt,"QSB alarms=%d joined=%d faults=%d control=%d\n",
  view.alarms,joined,view.faults,control_fault);
 fprintf(receipt,"QSB play=%u/%u mute=%u seek=%u reset=%u ball=%d action=%d\n",
  view.pauses,view.resumes,view.mutes,view.seeks,view.restarts,moves,actions);
 if (receipt!=stdout) fclose(receipt);
 return !(joined && !view.faults && !control_fault);
}
