/* Offline oracle, never installed. Use the guest's event reader and envelope. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "pitch.h"
#define U16 uint16_t
static int part,block[320],peak;
static void read_event(void);
static uint16_t tone(int *dst,unsigned char *lut,int n,int gain,uint16_t phase,uint16_t step){
 while(n--){
  *dst+=(int8_t)lut[phase>>8]*gain;
  if(abs(*dst)>peak)peak=abs(*dst);
  dst++;phase+=step;
 }
 return phase;
}
#include "engine.h"
static void read_event(void){
 if(fread(&next,8,1,stdin)!=1)exit(2);
}
int main(int argc,char **argv){
 int i,j;
 part=atoi(argv[1]);patches();
 for(i=0;i<3304;i++){
  perform(i);
  if(badscore)return 3;
  for(j=0;j<320;j++){int16_t v=block[j];fwrite(&v,2,1,stdout);}
 }
 fprintf(stderr,"%d %u\n",peak,attacks);
 return next.tick!=65535;
}
