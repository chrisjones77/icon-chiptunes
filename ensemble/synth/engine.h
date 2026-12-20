/* All phase tables are computed in the guest. No audio banks.
   The host test supplies the same unsigned 16-bit arithmetic. */
struct event {U16 tick,at,length; unsigned char key,velocity;};
struct lane {U16 dest,left,phase,step,age; int level,patch,decay;};
static struct event next;
static struct lane lanes[24];
static U16 attacks;
static int badscore;
static unsigned char cycles[6][256];
static int bend[]={0,2,3,4,3,2,0,-2,-3,-4,-3,-2};
static int decay[]={3,4,10,19,5,8,32,42,22,30};
/* Harmonic recipes: rounded reed, choir, pulse, tine, horn, upright,
   kick, claps, picked string and a glass bell. */
static int recipe[10][8]={
 {44,12,27,18,4,10,4,0},{48,21,7,17,14,3,0,3},
 {51,0,27,0,17,0,13,0},{59,23,0,14,0,0,0,9},
 {35,26,18,12,9,7,5,2},{71,27,12,7,0,0,0,0},
 {93,16,5,0,0,0,0,0},{65,4,22,0,12,0,0,0},
 {44,29,4,17,10,2,6,0},{52,0,6,0,24,0,0,15}
};
static int arc(p)
int p;
{
 int a;
 p&=255;a=p&127;
 a=(a*(128-a))/32;
 return p<128?a:-a;
}
static patches()
{
 int j,h,k,v,limit;
 U16 seed;
 seed=137;
 for(j=0;j<256;++j){
  /* Maximal-length noise register, fixed start for each boot. */
  seed=(seed>>1)^((seed&1)?0xB400U:0);
  cycles[5][j]=(seed>>8);
  for(k=0;k<5;++k){
   limit=k==0?8:(k==1?5:(k==2?3:(k==3?2:1)));
   v=0;
   for(h=1;h<=limit;++h) v+=recipe[part][h-1]*arc(h*j);
   cycles[k][j]=v/128;
  }
 }
}
static perform(t)
unsigned t;
{
 int i,j,n,a,g,d,p;
 struct lane *l;
 U16 step;
 memset(block,0,sizeof(block));
 if(!t) read_event();
 while(next.tick==t){
  for(i=0;i<24 && lanes[i].left;++i);
  if(i==24 || next.at>=320 || next.key>=128 || attacks>=3071){badscore=1;return;}
  l=lanes+i;
  p=next.key;
  l->dest=next.at;l->left=next.length;
  l->phase=0;l->age=0;
  l->level=next.velocity*128;
  l->decay=decay[part];
  step=pitch[p];
  l->patch=step<3850?0:(step<6200?1:(step<10240?2:(step<15360?3:4)));
  if(part==6 || part==7){
   if(p==36 || p==35){step=1800;l->decay=28;}
   else if(p==41 || p==43 || p==45 || p==47 || p==48 || p==50)step=1450+(p-41)*126;
   else{
    l->patch=5;
    l->phase=attacks*953U;
    step=(p==38 || p==40 || p==39)?123:235;
    l->decay=(p==42 || p==44)?61:38;
   }
  }
  l->step=step;
  ++attacks;
  read_event();
 }
 for(i=0;i<24;++i){
  l=lanes+i;
  while(l->left && l->dest<320){
   n=320-l->dest;
   if(n>l->left)n=l->left;
   if(n>80)n=80;
   if(l->left>80 && l->left-n<80)n=l->left-80;
   if(l->left<=80 && n>20)n=20;
   g=l->level/128;
   if(l->left<=80)g=g*l->left/80;
   step=l->step;
   if(part<2){
    if(l->age<2)g=g*(l->age+1)/3;
    if(l->age>=8)step+=(int)(step/900)*bend[l->age%12];
   }
   l->phase=tone(block+l->dest,cycles[l->patch],n,g,l->phase,step);
   if(l->step==1800 && (part==6 || part==7))l->step=1100;
   else if((part==6 || part==7) && l->patch!=5 && l->step>600)l->step-=l->step/5;
   l->level-=(l->level/128)*l->decay;
   ++l->age;
   l->dest+=n;l->left-=n;
  }
  l->dest=0;
 }
}
