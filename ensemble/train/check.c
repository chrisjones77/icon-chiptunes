/* Replay received readings into three test buffers, never into exported video. */
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
static unsigned char buf[6][38400],got[38400];
static void paint(int seg,unsigned off,int w,int h,int color) {
 int page=(seg-2)/2402;
 assert(page>=0 && page<6 && off<38400 && off%160+w<=160 && w>0 && h>0);
 while(h--) {
  assert(off+w<=38400);
  memset(buf[page]+off,color&255,w);
  off+=160;
 }
}
#define out_word(a,b) ((void)0)
#define main guest_main
#include "unit.c"
#undef main
int main(int argc,char **argv) {
 int k;
 FILE *in;
 assert(argc==3);
 in=fopen(argv[1],"rb");
 assert(in);
 u=atoi(argv[2]); ink=colors[u];
 bank[1]=7206;prepare(0);prepare(1);
 for(f=0;f<826;f++) {
  v[0]=getchar();v[1]=getchar();
  assert(v[0]>=0 && v[1]>=0);
  draw();
  assert(!fseek(in,8,SEEK_CUR));
  for(k=0;k<3;k++) {
   assert(!fseek(in,32,SEEK_CUR));
   assert(fread(got,1,38400,in)==38400);
   if(memcmp(buf[k+3*(f&1)],got,38400)) {
    fprintf(stderr,"Node %d frame %d page %d mismatch\n",u+32,f,k);
    return 1;
   }
  }
 }
 assert(fgetc(in)==EOF && getchar()==EOF);
 printf("Node %d verified 826 x 3 pages\n",32+u);
 return 0;
}
