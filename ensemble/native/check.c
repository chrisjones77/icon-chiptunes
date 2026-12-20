/* Independent RAM target for checking guest page captures. No media output. */
#include <string.h>
#include <stdio.h>
#include <assert.h>
#include "font.h"
#include "cues.h"
#define STRIDE 4
static int other,tile;
static unsigned char buf[38400];
static void paint(int seg,unsigned off,int w,int h,int color) {
 assert(seg==2 && off<38400 && off%160+w<=160 && w>0 && h>0);
 while(h--) {
  assert(off+w<=sizeof buf);
  memset(buf+off,color&255,w);
  off+=160;
 }
}
#include "scene.h"
int main(int argc,char **argv) {
 int i,k;
 FILE *f;
 unsigned char got[38400];
 assert(argc==7);
 for(tile=0;tile<6;tile++) {
  f=fopen(argv[tile+1],"rb");
  assert(f);
  for(i=0;i<3304;i+=4) {
   draw(i);
   assert(!fseek(f,40,SEEK_CUR));
   assert(fread(got,1,sizeof got,f)==sizeof got);
   for(k=0;k<38400;k++) if(got[k]!=buf[k]) {
    fprintf(stderr,"Node %d tick %d byte %d got %d expected %d\n",26+tile,i,k,got[k],buf[k]);
    return 1;
   }
  }
  assert(fgetc(f)==EOF);
  fclose(f);
  printf("Node %d matched 826 native pages\n",26+tile);
 }
 return 0;
}
