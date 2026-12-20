/* Build the current scope in the near buffer. Its horizontal units are
   pixel pairs, so even large numbers use aligned assembly fills. */
static stripe(x,y,w,h,c)
int x,y,w,h,c;
{
 paint(my_ds(),canvas+y*160+x,w,h,c*4369);
}
static numeral(x,n,c)
int x,n,c;
{
 int i,j,m;
 for(j=0;j<7;++j) {
  m=glyphs[26+n][j];
  for(i=0;i<5;++i) if(m&(16>>i)) stripe(x+i*4,54+j*8,4,8,c);
 }
}
static scope()
{
 int i,j,h,c,x,a,y,peak;
 unsigned offset;
 offset=(position%RING)*sizeof(block);
 memxcpy(my_ds(),trace,ring_seg,offset,sizeof(block));
 h=0;
 stripe(0,126,160,66,0);
 for(i=0;i<32;++i) {
  peak=0;
  for(j=i*10;j<i*10+10;j+=3) {
   a=trace[j];
   if(a<0) a=a==(-32767-1)?32767:-a;
   if(a>peak) peak=a;
  }
  if(peak>h) h=peak;
  x=i*5;
  y=peak/560;
  if(y>29) y=29;
  stripe(x,158-y,4,2*y+2,y>24?9:ink);
  if(y>1) stripe(x,158-y,4,2,5);
  if(y>4) stripe(x,162,4,y-2,2);
 }
 h/=192;
 if(h>99) h=99;
 level=h>level?h:(level+h)/2;
 c=level>88?9:ink;
 stripe(63,50,93,62,1);
 numeral(65,level/10,c);
 numeral(89,level%10,c);
 for(i=0;i<10;++i) stripe(119,105-i*6,31,4,level>i*10?(i>7?9:ink):2);
 rows(50,142);
}
