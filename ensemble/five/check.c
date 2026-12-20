#include <stdio.h>
#include <string.h>
#include "font.h"
static unsigned char tile[60][80];
static int fill(int x,int y,int w,int h,int c){
 while(h--) memset(tile[y++]+x,c,w);
 return 0;
}
#include "art.h"
int main(void){
 int f,n;
 for(f=0;f<60;++f) for(n=0;n<32;++n){
  draw(n,f);
  fwrite(tile,1,sizeof(tile),stdout);
 }
 return 0;
}
