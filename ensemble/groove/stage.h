/* Packed score dynamics, 0..15. Every movement uses the guest DMA clock. */
static int voice,low,kick,brass;
static dynamics()
{
 voice=sing[frame]&15;
 low=sing[frame]>>4;
 kick=band[frame]&15;
 brass=band[frame]>>4;
}
/* Two banks of chase lamps and crossed rays flare on the drum hits. */
static rays()
{
 int i,x,y,a,c,h;
 for(i=0;i<2;++i) {
  a=i?brass:kick;
  h=2+a/3;
  c=i?11:12;
  for(y=0;y<h;++y) {
   x=i?146-y*4:7+y*4;
   rect(x,75-6*y,8,4,y+1==h?5:c);
   if(a>6) rect(i?x-12:x+14,75-6*y,4,2,c);
  }
 }
}
/* A microphone on a stand, plus the singer's cue lamp. */
static mic(x,y)
int x,y;
{
 int i;
 rect(x-1,y+4,3,99-y,3);
 rect(x-7,101,15,3,4);
 rect(x-6,y-6,13,16,0);
 rect(x-5,y-5,11,13,4);
 for(i=0;i<3;++i) rect(x-4,y-3+3*i,9,1,1);
 rect(x-2,y+10,5,3,voice>3?7:9);
 if(voice>6) {
  rect(x+9,y,3+voice/3,2,11);
  rect(x+8,y-7,4,3,5);
  rect(x+11,y-10,3,3,5);
 }
}
static singmouth(x,y)
int x,y;
{
 int h,w;
 h=2+voice*2/3;
 w=7+voice/2;
 rect(x-w,y,2*w,h,0);
 if(voice>1) rect(x-w+2,y,2*w-4,2,5);
 if(voice>5) rect(x-w/2,y+h-3,w,3,9);
}
/* Three backup singers share the harmony stem. Different poses and
   hairstyles, never three invented audio parts. */
static trio()
{
 int i,x,y,c,w,h,s,hair,m,hand;
 m=harmony[frame];
 h=2+m/2;
 for(i=0;i<3;++i) {
  c=i==0?12:(i==1?7:13);
  hair=i==0?8:(i==1?2:10);
  s=wave[(frame+i*5)&15]/2;
  x=29+51*i+s;
  y=54+(i==1?-5:0)-kick/4+s;
  /* Singing group in coordinated stage jackets, each with a lapel. */
  rect(x-18,y+28,37,75-y,1);
  rect(x-16,y+29,33,73-y,c);
  rect(x-8,y+29,17,7,4);
  rect(x-4,y+35,9,5,0);
  rect(x-2,y+39,5,61-y,1);
  hand=76-m-kick/3+s;
  rect(x-22,hand,6,90-hand,c);
  rect(x-23,hand-4,7,8,11);
  /* Side ponytail, high bun and bob. */
  rect(x-17,y-5,35,34,hair);
  rect(x-13,y-9,27,7,hair);
  if(!i) {
   rect(x-23,y-5,7,18,hair);
   rect(x-20,y-5,5,6,c);
  } else if(i==1) {
   rect(x-9,y-15,19,10,hair);
   rect(x-10,y-10,21,3,c);
  } else {
   rect(x-19,y+16,39,14,hair);
   rect(x+10,y-7,7,6,c);
  }
  rect(x-13,y+1,27,24,8);
  rect(x-12,y+1,25,22,10);
  rect(x-9,y+22,19,4,10);
  rect(x-13,y-2,12,7,hair);
  rect(x-1,y-2,7,4,hair);
  rect(x-16,y+18,4,6,11);rect(x+13,y+18,4,6,11);
  for(w=-1;w<=1;w+=2) {
   rect(x+w*6-3,y+7,7,5,5);
   rect(x+w*6-3,y+6,7,2,0);
   rect(x+w*8-1,y+4,2,3,0);
   if((frame+7*i)%21) rect(x+w*6-1,y+7,3,5,0);
   else rect(x+w*6-3,y+7,7,5,10);
  }
  rect(x-6,y+15,13,h,9);
  rect(x-4,y+15,9,h,0);
  if(m>5) rect(x-3,y+15,7,2,5);
  rect(x+11,y+21,2,81-y,3);
  rect(x+7,y+15,9,9,1);
  rect(x+8,y+16,7,6,4);
  rect(x+8,y+18,7,2,2);
 }
}
