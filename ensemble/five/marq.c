#include <stdio.h>
#include "font.h"
#define DISPLAY 0xF700
#define HEADER 0xF708
static unsigned screen_seg,console_seg,console_mode,back,page,save,colours;
static unsigned char canvas[160];
static unsigned movie_palette[]={0x2100,0x5320,0x8530,0xCB70,0xFED0,0xFFFF,0xAD20,0x9F60,0x3590,0x36F0,0x4AF0,0x7EF0,0xC5F0,0xF790,0xF640,0x4210};
#include "display.h"
static int lex;
static int inks[]={0,0,1,1,3,3,1,1,2,2,2,2,1,1,2,0};
static fill(x,y,w,h,c)
int x,y,w,h,c;
{
 unsigned off;
 if(lex){
  off=y*320+x;
  paint(back,off,w,h*2,inks[c]*0x5555);
  paint(back,off+80,w,h*2,inks[c]*0x5555);
 }else paint(back+2,y*640+x*2,w*2,h*4,c*4369);
}
#include "art.h"
static setup()
{
 unsigned pair[2];
 if(lex){
  memxcpy(my_ds(),pair,0,0x180,4);
  memxcpy(my_ds(),&page,pair[1],pair[0]+0x62,2);
  if(page<0x800 || (io_in(0xF983)&5)!=5) return 0;
  colours=nv_read(11);
  save=alloc_segment(1200);
  back=alloc_segment(1200);
  if(!save || !back) return 0;
  memxcpy(save,0,page,0,19200);
  io_out(0xF900,0);io_out(0xF902,14);io_out(0xF904,11);io_out(0xF906,15);
  io_out(0xF983,io_in(0xF983)&~4);
 }else{
  back=alloc_segment(2402);
  if(!back || !screen_open()) return 0;
  memxcpy(back,0,my_ds(),movie_palette,32);
 }
 return 1;
}
main(argc,argv)
int argc;
char **argv;
{
 int n,i;
 unsigned start,swap;
 if(argc!=2) return 1;
 n=atoi(argv[1]);if(n<0 || n>31) return 2;
#ifdef MIXED
 lex=machine_kind()!=3;
#else
 lex=n==3;
#endif
 if(!setup()) return 3;
 draw(n,0);
 getchar();
 start=get_ticks();
 for(i=0;i<60;++i){
  while((unsigned)(get_ticks()-start)<i*4);
  if(lex) memxcpy(page,0,back,0,19200);
  else {
   out_word(HEADER,back);
   swap=back;back=screen_seg;screen_seg=swap;
  }
  if(i<59) draw(n,i+1);
 }
 while((unsigned)(get_ticks()-start)<244);
 if(lex){
  memxcpy(page,0,save,0,19200);
  for(i=0;i<4;++i) io_out(0xF900+2*i,(colours>>(4*i))&15);
  io_out(0xF983,io_in(0xF983)|5);
  free_segment(save);
 }else screen_close();
 free_segment(back);
 return 0;
}
