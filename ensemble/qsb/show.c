#include "pages.h"
/* Eight instrumentalists each release two or three satellite displays.
   Every machine has its own framebuffer. No streamed animation data. */
static char service[]="QSBW0";
static int satellites[3],count,frames;
static join_wall()
{
 int i,id,m,p;
 if(!part) return 0;
 if(part<=8){
  service[4]='0'+part;
  if(!name_attach(service,15+part))return 51;
  count=part==8?2:3;
  for(i=0;i<count;++i){
   id=receive(0,&m,2);
   if(!id || id==-1 || m!=1234)return 52;
   satellites[i]=id;
  }
 }else{
  p=1+(part-9)%8;
  service[4]='0'+p;
  for(i=0;i<100;++i){
   id=name_locate(service,15+p,2);
   if(id && id!=-1)break;
   set_timer(0,1,3);
  }
  if(!id || id==-1)return 53;
  m=1234;
  if(send(id,&m,&m,2)!=id || m!=4321)return 54;
 }
 return 0;
}
static flip()
{
 unsigned swap;
 if(lex)memxcpy(page,0,back,0,19200);
 else{
  out_word(HEADER,back);
  swap=back;back=screen_seg;screen_seg=swap;
 }
 ++frames;
}
static play()
{
 unsigned offset,start,drawn;
 int i,err,m;
 char path[20];
 if(part<9){
  ring_seg=alloc_segment(WORDS/4);
  if(!ring_seg)return 41;
  sprintf(path,"/blue/p%d",part);
  if(!load_bank(path,&bank[0],40016U))return 50;
  patches();
 }
 for(i=0;i<4 && sizes[part][i];++i){
  sprintf(path,"/blue/d%dx%d",part,i);
  if(!load_bank(path,&bank[i+1],sizes[part][i]))return 60;
 }
 if(part>=9 && !lex){
  ring_seg=alloc_segment(2560);
  if(!ring_seg)return 61;
  for(i=0;i<64;++i)memxcpy(ring_seg,i*sizeof(block),my_ds(),block,sizeof(block));
  clockseg=ring_seg;
  io_out(0xF7E2,24);
  io_out(0xF7E4,124);
  io_out(0xF7E6,47);
  out_word(0xF6C4,0xF7E8);
  out_word(0xF6C6,0);
 }
 if(!setup())return 42;
 draw();
 if(lex)while((getchar()&255)!=32);
 err=join_wall();
 if(err)return err;
 if(lex){
  start=get_ticks();
  for(i=0;i<1083;++i){
   while((unsigned)(get_ticks()-start)<i*4)set_timer(0,1,1);
   flip();
   if(i<1082)draw();
  }
  while((unsigned)(get_ticks()-start)<TICKS)set_timer(0,1,1);
  position=TICKS;
  return 0;
 }
 if(part<9)err=ensemble();
 else{count_in();running=1;}
 if(err)return err;
 m=4321;
 for(i=0;i<count;++i)reply(satellites[i],&m,2);
 drawn=0;
 while(running){
  offset=WORDS*2-in_word(0xF6C8);
  if(offset>=WORDS){
   rewind_ring();
   offset=WORDS*2-in_word(0xF6C8);
   origin+=RING;
  }
  position=origin+offset/SLOT;
  if(position>=TICKS){position=TICKS;break;}
  if(part<9){
  if(badscore)return 62;
  if(position>=produced)return 61;
  while(produced<position+28)render_slot(produced++);
  }
  if(drawn<=position/4){
   flip();
   ++drawn;
   if(drawn<1083)draw();
  }
  if(offset%SLOT<30)set_timer(0,1,1);
 }
 return 0;
}
main(argc,argv)
int argc;
char **argv;
{
 int err,i;
 FILE *file;
 if(argc!=3)return 1;
 part=atoi(argv[2]);
 if(part<0 || part>31)return 2;
 lex=part==31;
 set_priority(7);
 err=play();
 if(!lex){
  io_out(0xF7E0,8);
  out_word(0xF6CA,4);
  out_word(0xF7E8,0);
 }
 if(lex && save && back){
  memxcpy(page,0,save,0,19200);
  for(i=0;i<4;++i)io_out(0xF900+2*i,(colours>>(4*i))&15);
  io_out(0xF983,io_in(0xF983)|5);
 }else if(screen_seg)screen_close();
 if(save)free_segment(save);
 if(back)free_segment(back);
 for(i=0;i<5;++i)if(bank[i])free_segment(bank[i]);
 if(ring_seg)free_segment(ring_seg);
 file=fopen(argv[1],"w");
 if(!file)return 1;
 fprintf(file,"tile=%d frames=%d ticks=%u probes=%d notes=%u error=%d\n",part,frames,position,tx.probes,attacks,err);
 fclose(file);
 return err;
}
