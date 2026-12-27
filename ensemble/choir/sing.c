/* Quantum C, original ICON. Reuse the four-colour console primitives. */
#include <stdio.h>
#include "font.h"
#include "face.h"
#define PORT 0xFA01
static unsigned char song[31000];
static struct { unsigned at; char word[12]; } cues[600];
static struct { int magic,role,seq,stamp; } msg;
static char *names[]={"LEAD","ALTO","MEZZO","HIGH"};
static int singer;
static portrait()
{
 int i;
 box(0,0,80,60,0);
 box(0,0,80,10,1);
 label(3,1,names[singer],0);
 label(37,1,"TMS5220",0);
 if(singer==1)io_out(0xF902,12);
 if(singer==2)io_out(0xF902,10);
 if(singer==3)io_out(0xF902,13);
 box(17,15,46,29,2);
 box(21,12,38,33,2);
 box(21,12,38,5,1);
 box(17,15,5,7+singer*4,1);
 box(58,15,5,7+singer*4,1);
 box(12,21,5,13,3);box(63,21,5,13,3);
 box(26,21,9,8,3);box(45,21,9,8,3);
 box(29,22,4,6,0);box(48,22,4,6,0);
 if(!singer){box(24,29,32,3,0);box(21,30,6,5,0);box(53,30,6,5,0);}
 if(singer==1){box(19,12,12,4,3);box(33,12,12,4,3);}
 if(singer==2){box(35,23,10,2,0);box(21,20,17,2,0);box(42,20,17,2,0);}
 if(singer==3){box(14,17,7,4,3);box(59,17,7,4,3);}
 box(35,36,10,1,0);
 for(i=0;i<singer+1;i++) box(24+i*9,12,6,2,3);
}
static word(i)
int i;
{
 int n,h;
 n=strlen(cues[i].word);
 h=n?3+(i%4)*2:1;
 box(2,49,76,8,0);
 label(40-3*n,49,cues[i].word,3);
 box(28,32,24,10,2);
 box(30,37-h/2,20,h,0);
 if(n)box(34,37-h/2,12,2,3);
}
static play()
{
 int i,id,at,n,idx,words;
 unsigned start;
 FILE *f;
 char path[20];
 sprintf(path,"/pipe/v%d",singer);
 f=fopen(path,"r");
 if(!f)return 10;
 if(fread(&words,2,1,f)!=1 || words<1 || words>600)return 11;
 if(fread(cues,sizeof(cues[0]),words,f)!=words)return 12;
 n=fread(song,1,31000,f);
 fclose(f);
 if(n<16 || n>=31000)return 13;
 if(!init())return 14;
 portrait();
 while((getchar()&255)!=32) ;
 id=name_locate("WRBGBAND",24,sizeof(msg));
 if(!id || id==-1)return 15;
 msg.magic=2345;msg.role=12+singer;msg.seq=0;
 set_timer(1,1,24000);
 if(send(id,&msg,&msg,sizeof(msg))!=id || msg.role!=12+singer)return 16;
 set_timer(4,1,0);
 start=get_ticks();
 io_out(PORT,0x60);
 at=idx=0;
 for(;;) {
  while(at<n && (io_in(PORT)&64))io_out(PORT,song[at++]);
  if(!(io_in(PORT)&128))break;
  if(idx<words && at>=cues[idx].at)word(idx++);
  if((unsigned)(get_ticks()-start)>22000U)return 17;
 }
 if(at!=n || idx!=words)return 18;
 return 0;
}
main(argc,argv)
int argc;
char **argv;
{
 int err;
 FILE *f;
 if(argc!=3)return 1;
 singer=argv[2][0]-'0';
 if(singer<0 || singer>3)return 2;
 set_priority(7);
 err=play();
 if(savepage)finish();
 f=fopen(argv[1],"w");
 if(f){fprintf(f,"VOICE %d error=%d\n",singer,err);fclose(f);}
 return err;
}
