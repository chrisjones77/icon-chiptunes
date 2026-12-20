/* ICON2 process station. Fictional engineering units from the local DMA ring. */
static char *tag[]={"FIT 101","LIT 102","PIT 201","AIT 202","FIT 301","PIT 302","SIT 401","AIT 402","LIT 501","FIT 502"};
static char *unit[]={"L/S","PCT","KPA","MG/L","L/S","KPA","RPM","NTU","PCT","L/S"};
static char *what[]={"INTAKE FLOW","WET WELL","AIR HEADER","OXYGEN","RETURN FLOW","PUMP HEAD","RAKE DRIVE","TURBIDITY","UV CHANNEL","OUTFLOW"};
static int tones[]={3,3,7,7,11,11,12,12,13,13};
static int level,head;
static panel()
{
 char number[4];
 int j;
 ink=tones[part];
 box(0,0,320,40,ink);
 label(10,10,roles[part],0,3);
 sprintf(number,"%d",ids[part]);
 box(260,4,55,32,0);
 label(270,10,number,5,3);
 box(0,42,320,79,1);
 label(12,53,tag[part],4,2);
 label(12,83,unit[part],ink,3);
 for(j=0;j<64;++j) box(0,127+j,320,1,j%16==0?2:0);
 for(j=0;j<8;++j) box(j*40,127,1,64,2);
 rows(0,197);
 box(0,199,320,41,1);
 box(0,199,6,41,ink);
 label(15,208,what[part],5,3);
 rows(199,41);
}
static scope()
{
 int i,a,h,x,y,j,c,v;
 unsigned offset;
 char digits[4];
 offset=(position%RING)*sizeof(block);
 memxcpy(my_ds(),trace,ring_seg,offset,sizeof(block));
 h=0;
 for(i=0;i<320;i+=3) {
  a=trace[i];
  if(a<0) a=-a;
  if(a>h) h=a;
 }
 v=h/192;
 if(v>99) v=99;
 if(v>level) level=v;
 else level=(level*3+v)/4;
 c=level>88?9:ink;
 digits[0]='0'+level/10;
 digits[1]='0'+level%10;
 digits[2]=0;
 box(126,50,181,62,1);
 label(131,54,digits,c,8);
 for(i=0;i<10;++i) box(239,105-i*6,60,4,level>i*10?(i>7?9:ink):2);
 rows(50,62);
 /* Scanning recorder with a dark gap ahead of the pen. */

 y=level*3/5;
 for(j=0;j<2;++j) {
  x=((head+j)%64)*5;
  for(i=0;i<1;++i) {
   vertical(screen_seg+2,127*160+(x/2+i*2)/2*2,0,64);
   if(!j) {
    if(y) vertical(screen_seg+2,(191-y)*160+(x/2+i*2)/2*2,ink*4369,y);
    vertical(screen_seg+2,(189-y)*160+(x/2+i*2)/2*2,21845,2);
   }
  }
 }
 head=(head+1)%64;
}
