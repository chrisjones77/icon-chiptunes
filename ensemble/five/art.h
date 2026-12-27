/* Shared 640 x 240 stage, 4 x 4 physical pixels per dot. */
static int ox,oy,f;
static int bounce[]={0,3,5,6,6,5,3,0,-3,-5,-6,-6,-5,-3};
static b(x,y,w,h,c)
int x,y,w,h,c;
{
 x-=ox;y-=oy;
 if(x<0){w+=x;x=0;}
 if(y<0){h+=y;y=0;}
 if(x+w>80) w=80-x;
 if(y+h>60) h=60-y;
 if(w>0 && h>0) fill(x,y,w,h,c);
}
static word(x,y,s,z,c)
int x,y,z,c;
char *s;
{
 int i,j,k,m,a;
 if(y>=oy+60 || y+7*z<=oy) return;
 while(*s && x<ox+80){
  if(x+5*z>ox && *s!=' ') {
   for(k=0;glyph_keys[k] && glyph_keys[k]!=*s;++k);
   if(glyph_keys[k]) for(i=0;i<7;++i) {
    m=glyphs[k][i];
    for(j=0;j<5;++j) if(m&(16>>j)){
     a=c;
     if(c==16) a=(i==0?5:i<3?11:i<5?10:9);
     if(c==17) a=(i==0?5:i<4?6:7);
     if(c>15 && ((x/z+j+i+62-f)%19)==0) a=5;
     b(x+j*z,y+i*z,z,z,a);
    }
   }
  }
  ++s;x+=6*z;
 }
}
static beaver(x,d)
int x,d;
{
 int y,i,j,t;
 if(x-55>=ox+80 || x+55<=ox || oy<60) return;
 t=bounce[(f+(d==1?0:6))%14];y=111+t/2;
 b(x-31,y+35,63,74,8);b(x-24,y+41,49,57,10);
 for(i=-1;i<=1;i+=2){
  b(x+28*i-8,y-12,17,18,8);b(x+28*i-4,y-8,9,10,9);
 }
 b(x-35,y,71,46,8);b(x-29,y-6,59,56,8);
 b(x-27,y-14,55,15,11);b(x-39,y-2,79,6,10);
 b(x-21,y-17,43,5,11);b(x-20,y-12,5,10,5);
 for(i=-1;i<=1;i+=2){
  j=x+i*14;
  b(j-10,y+7,21,17,0);b(j-7,y+9,6,4,6);b(j-1,y+13,5,4,5);
  b(j-13,y+28,27,11,10);
 }
 b(x-7,y+12,15,4,0);b(x-9,y+23,19,8,0);
 b(x-14,y+36,29,10+t,0);b(x-8,y+36,7,10,5);b(x+1,y+36,7,10,5);
 /* Banjo neck and picking paw. */
 for(i=0;i<12;++i) {
  j=x+d*i*4;
  b(j-5,180-i*3,11,9,11);b(j-3,182-i*3,6,3,8);
 }
 for(i=-6;i<=6;++i){
  j=26-i*i/2;
  b(x-j,179+i*4,2*j,4,11);
  if(i>-6 && i<6)b(x-j+4,179+i*4,2*j-8,4,5);
 }
 b(x-4,170,8,20,1);b(x-20,177,41,2,8);
 b(x-13*d-6,170+(f%3)*6,15,12,8);
 b(x+31*d-6,151+t,14,14,8);
}
static draw(n,t)
int n,t;
{
 int i,x,y,l;
 char code[6];
 f=t;ox=(n%8)*80;oy=(n/8)*60;
 fill(0,0,80,60,0);
 for(i=0;i<11;++i){
  x=(i*37+f*3+n*17)%78;y=(i*17+n*13+f)%58;
  fill(x,y,2,2,(i+f)%4?2:5);
 }
 if(f<12){
  for(i=0;i<5;++i)code[i]=(n&(16>>i))?'1':'0';
  code[5]=0;
  l=(n<=f*3);
  fill(4,9,72,42,l?7:1);fill(6,11,68,38,0);
  word(ox+11,oy+24,code,2,l?11:2);
  for(i=0;i<5;++i) fill(12+i*12,16,9,4,code[i]=='1'?5:2);
  if(f>7) fill(0,0,80,(f-7)*13,6);
  return;
 }
 if(oy==0) for(i=0;i<8;++i)
  fill(i*10+1,2,7,4,(i+f)%3?9:11);
 if(oy==0) word(234,10,"WASI RIVER BLUEGRASS PRESENTS",1,5);
 beaver(51,1);beaver(588,-1);
 if(f<47){
  y=21+(f<18?(18-f)*(18-f)*3:0);
  word(29,y+5,"5-BIT ICON",10,15);word(25,y,"5-BIT ICON",10,16);
  x=143+(f<23?(23-f)*53:0);
  word(x+3,113,"VIDEO WALL",6,1);word(x,109,"VIDEO WALL",6,17);
#ifdef MIXED
  word(141,167,"4 ICON1 + 27 ICON2 + 1 LEXICON",2,5);
#else
  word(201,167,"31 ICON2 + 1 LEXICON",2,5);
#endif
  word(207,187,"32 SCREENS / 5 BITS",2,11);
 }else{
  word(156,28,"THE PIPE",7,17);
  word(239,93,"SAYS",7,16);
  word(216,152+bounce[f%14],"WHO?",9,16);
 }
 for(i=0;i<8;++i){
  x=ox+i*10;
  y=218+bounce[(f+i+(n%8)*8)%14]/2;
  if(f>=55)y-=(f-55)*(f-55)*14;
  b(x,y,10,240-y,2);b(x,y,10,4,6);b(x,y,6,2,5);
 }
}
