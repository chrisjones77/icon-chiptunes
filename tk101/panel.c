/* TK-101 offline classroom exercise. Quantum C, QNX 2. */
typedef struct iocb FILE;
extern FILE *stdin;
extern FILE *fopen();
unsigned pal[16]={0x3100,0xefa0,0x4cf0,0x9d30,0x4210,0xffd0,0x5af0,0x6c30,
 0x5320,0xfed0,0x38e0,0x7e50,0x2100,0xcfe0,0x6df0,0xac30};
unsigned atlas,page,screen,song[3],ctl,base,mode;
int level,pump,sel,spill,win,low;
char bar[160];
unsigned load(name,n)
char *name;
unsigned n;
{
 FILE *f; unsigned p,i; char buf[160];
 f=fopen(name,"r");if(!f)return 0;
 p=alloc_segment(n/16);if(!p)return 0;
 for(i=0;i<n;i+=160){
  if(fread(buf,1,160,f)!=160)return 0;
  memxcpy(p,i,my_ds(),buf,160);
 }
 fclose(f);return p;
}
blit(x,y,w,h,off)
int x,y,w,h;unsigned off;
{
 int j;
 for(j=0;j<h;j++)
  memxcpy(screen,(unsigned)(y+j)*160+x/2,atlas,off+j*(w/2),w/2);
}
box(x,y,w,h,col)
int x,y,w,h,col;
{
 int j;
 for(j=0;j<w/2;j++)bar[j]=col*17;
 for(j=0;j<h;j++)memxcpy(screen,(unsigned)(y+j)*160+x/2,my_ds(),bar,w/2);
}
quiet(){
 io_out(0xf7e0,ctl);out_word(0xf6ca,4);out_word(0xf7e8,0);
}
play(n)
int n;
{
 long a;
 quiet();a=(long)song[n]*16L;
 io_out(0xf7e2,19);io_out(0xf7e4,124);io_out(0xf7e6,49);
 out_word(0xf6c0,(unsigned)a);out_word(0xf6c2,(unsigned)(a>>16));
 out_word(0xf6c4,0xf7e8);out_word(0xf6c6,0);out_word(0xf6c8,8000);
 out_word(0xf6ca,0x16a7);io_out(0xf7e0,ctl|1);
}
focus(){
 int i,x,c;
 for(i=0;i<3;i++){
  x=8+i*103;c=i==sel?2:8;
  box(x,194,96,2,c);box(x,222,96,2,c);
 }
}
draw(){
 int i,n,d,h,msg,b;
 n=level;h=n/10;
 for(i=3;i>=0;i--){
  d=n%10;if(!n && i!=3)d=10;
  blit(196+i*24,48,24,32,38400U+384*d);n/=10;
 }
 box(138,45,40,100,4);box(138,145-h,40,h,level>=900?10:7);
 blit(240,142,54,16,42624U+pump*432);
 msg=0;
 if(low)msg=4;
 if(win)msg=3;
 if(level>=900)msg=pump?1:5;
 if(spill)msg=2;
 blit(8,174,304,16,43488U+msg*2432);
 focus();
 /* Visible diagnostic lamps, low bit first. */
 b=level/10+pump*128+spill*256+win*512+low*1024+2048;
 for(i=0;i<12;i++){box(236+i*6,230,4,4,(b&1)?1:4);b>>=1;}
}
reset(){
 level=800;pump=0;spill=0;win=0;low=0;
}
step(){
 int old;
 old=level;
 if(pump)level+=30;
 level-=10;low=0;
 if(level<0){level=0;low=1;}
 if(level>1000){level=1000;spill=1;}
 win=old==900 && level==890 && !spill;
 play(level>=900?2:(pump?0:1));
}
main(){
 int x,last,pos,c,action,prev;
 stdin=fopen("$con","r");
 atlas=load("/tmp/panel",58080U);page=alloc_segment(2402);
 song[0]=load("/tmp/roll",16000);song[1]=load("/tmp/chop",16000);
 song[2]=load("/tmp/bell",16000);
 if(!stdin || !atlas || !page || !song[0] || !song[1] || !song[2]){
  printf("Media load failed\n");return 1;
 }
 ctl=io_in(0xf7e0);if(ctl==255)ctl=0;
 if((ctl&1)||(in_word(0xf6ca)&2)){printf("DAC busy\n");return 1;}
 screen=page+2;base=in_word(0xf708);mode=io_in(0xf700);
 memxcpy(page,0,my_ds(),pal,32);
 blit(0,0,320,240,0);reset();sel=0;draw();
 out_word(0xf708,page);io_out(0xf700,(mode&112)|5);
 track_start();last=track_x();pos=52;
 for(;;){
  x=track_x();pos+=x-last;last=x;
  if(pos<0)pos=0;if(pos>308)pos=308;
  prev=sel;sel=pos/103;if(prev!=sel)focus();
  if(char_waiting(stdin)){
   c=getchar()&255;if(c=='q')break;
   action=-1;
   if(c==128||c==251||c==253||c==141||c==32)action=sel;
   if(c=='p')action=0;if(c=='s')action=1;if(c=='r')action=2;
   if(action==0)pump=!pump;
   if(action==1)step();
   if(action==2){reset();quiet();}
   if(action>=0)draw();
  }
  set_timer(0,1,1);
 }
 track_stop();quiet();out_word(0xf708,base);io_out(0xf700,mode&127);
 return 0;
}
