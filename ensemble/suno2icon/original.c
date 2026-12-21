/* Original ICON, shared 50 ms transport or external-speech mode. */
#define TI 0xFA01
static unsigned char data[39000U];
static int role,used;
static struct {int magic,role,seq,stamp;} m;
static cue()
{
 int i,id,peer[10];
 m.magic=2345;m.role=role;m.seq=0;m.stamp=0;
 if(!role){
  while((getchar()&255)!=32);
  if(!name_attach("SUNOBAND",24))return 11;
  for(i=1;i<COUNT;++i)peer[i]=0;
  for(i=1;i<COUNT;++i){
   id=receive(0,&m,sizeof(m));
   if(!id||id==-1||m.magic!=2345||m.role<1||m.role>=COUNT||peer[m.role])return 12;
   peer[m.role]=id;
  }
  for(i=1;i<COUNT;++i){m.role=i;reply(peer[i],&m,sizeof(m));}
 }else{
  for(i=0;i<2400;++i){
   id=name_locate("SUNOBAND",24,sizeof(m));
   if(id && id!=-1)break;
   set_timer(0,1,1);
  }
  if(!id||id==-1||send(id,&m,&m,sizeof(m))!=id||m.role!=role)return 13;
 }
 return 0;
}
static play()
{
 unsigned start,now;
 int err;
 FILE *f;
 char path[20];
 sprintf(path,"/suno/o%d",role);
 f=fopen(path,"r");
 if(!f)return 20;
 if(fread(data,1,lengths[role],f)!=lengths[role])return 21;
 fclose(f);
 printf("SUNO READY %d\n",role);
 set_timer(1,1,24000);
 err=cue();
 set_timer(4,1,0);
 if(err)return err;
 start=get_ticks();
 if(talk[role]){
  io_out(TI,0x60);
  for(;;){
   while(used<lengths[role] && (io_in(TI)&64))io_out(TI,data[used++]);
   if(!(io_in(TI)&128))break;
   if((unsigned)(get_ticks()-start)>TICKS+60)return 31;
  }
  if(used!=lengths[role])return 32;
 }else{
  speaker_open();
  for(;;){
   now=get_ticks()-start;
   if(now>=TICKS)break;
   speaker(hz[data[now]]);
   ++used;
   set_timer(0,1,1);
  }
  speaker_close();
 }
 return 0;
}
main(argc,argv)
int argc;
char **argv;
{
 int err;
 FILE *f;
 if(argc!=3)return 1;
 role=argv[2][0]-'0';
 if(role<FIRST || role>=COUNT)return 2;
 set_priority(7);
 err=play();
 f=fopen(argv[1],"w");
 if(!f)return 1;
 fprintf(f,"NODE %d used=%d error=%d\n",ids[role],used,err);
 fclose(f);
 return err;
}
