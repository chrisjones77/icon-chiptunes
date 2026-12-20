/* Score entries are little-endian QNX words. Tick + sample offset preserve
   note-on times. The event bank ends with an all-ones sentinel. */
struct event {unsigned tick,at,length; unsigned char key,velocity;};
static struct event next;
static struct lane {unsigned dest,left,source,base,seg,gain;} lanes[24];
static unsigned attacks;
static unsigned char sample[320];
static int badscore;
static read_event()
{
 memxcpy(my_ds(),&next,bank[5],attacks*8,8);
}
static perform(t)
unsigned t;
{
 int i,j,n,a,tail;
 struct lane *l;
 memset(block,0,sizeof(block));
 if(!t) read_event();
 while(next.tick==t) {
  for(i=0;i<24 && lanes[i].left;++i) ;
  if(i==24 || next.at>=320 || next.key>=50 || attacks>=3071) {badscore=1;return;}
  l=lanes+i;
  l->dest=next.at;
  l->left=next.length;
  l->source=0;
  l->base=(next.key%10)*5120U;
  l->seg=bank[next.key/10];
  l->gain=next.velocity;
  ++attacks;
  read_event();
 }
 for(i=0;i<24;++i) {
  l=lanes+i;
  while(l->left && l->dest<320) {
   n=320-l->dest;
   if(n>l->left) n=l->left;
   if(n>5120-l->source) n=5120-l->source;
   memxcpy(my_ds(),sample,l->seg,l->base+l->source,n);
   tail=l->left-n;
   if(tail<32) {
    for(j=n-1;j>=0 && tail<32;--j) {
     a=sample[j]; if(a>=128) a-=256;
     sample[j]=(a*(++tail))/32;
    }
   }
   sample_mix(block+l->dest,sample,n,l->gain);
   l->left-=n;
   l->dest+=n;
   l->source+=n;
   if(l->source==5120) l->source=2560;
  }
  l->dest=0;
 }
}
