#include "sizes.h"
static unsigned at,listno,rects[768];
static draw()
{
 unsigned n,i,off,w,h,c;
 memxcpy(my_ds(),&n,bank[listno+1],at,2);
 if(n==65535U){
  ++listno;
  at=0;
  memxcpy(my_ds(),&n,bank[listno+1],at,2);
 }
 at+=2;
 if(!n)return;
 memxcpy(my_ds(),rects,bank[listno+1],at,n*6);
 at+=n*6;
 if(!lex)draw_run(back+2,rects,n);
 else for(i=0;i<3*n;i+=3){
  off=rects[i];w=rects[i+1]&255;h=rects[i+1]>>8;c=rects[i+2];
  paint(back,off,w,h,c);
  paint(back,off+80,w,h,c);
 }
}
