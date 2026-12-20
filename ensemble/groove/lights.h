/* Live stereo pairs. Use the larger reading of the two most recent
   blocks so a short attack does not disappear in a relay batch. */
static lights()
{
 int i,j,a,b,h,x,y,k,s;
 a=hist[0][(f-1)%64];if(v[0]>a) a=v[0];
 b=hist[1][(f-1)%64];if(v[1]>b) b=v[1];
 if(!u) {
  /* Two rows of chasing footlights beneath the title. */
  for(i=0;i<18;++i) {
   x=6+8*i;
   rect(x,84,6,5,a>i*5?3:1);
   rect(x,91,6,5,b>(17-i)*5?7:1);
  }
 }
 if(u==1) {
  for(i=0;i<16;++i) {
   rect(54+i*6,41,5,4,a>6*i?7:1);
   rect(54+i*6,47,5,4,b>6*i?11:1);
  }
 }
 if(u==2 || u==3) {
  /* A pair of bellows on the right of the clock or counter. */
  x=u==2?112:85;
  k=u==2?6:8;
  for(i=0;i<k;++i) {
   y=(u==2?39:40)+6*(k-i-1);
   rect(x,y,k*3,5,a*k>i*100?ink:1);
   rect(x+k*3+3,y,k*3,5,b*k>i*100?11:1);
  }
 }
 if(u==4) {
  /* Peak memory stays on the thin upper rails. Fast bars follow the
     guitar and FX. A scrolling history below records the gaps too. */
  for(i=0;i<2;++i) {
   y=50+i*32;
   for(j=0;j<22;++j) {
    x=38+j*5;
    rect(x,y,4,3,hi[i]>j*4?13:2);
    rect(x,y+5,4,11,(i?b:a)>j*4?(i?7:13):1);
   }
  }
  for(j=0;j<30;++j) {
   h=hist[0][(f+35+j)%64]+hist[1][(f+35+j)%64];
   h=h/15;
   x=6+j*5;
   rect(x,102,4,15,0);rect(x,115-h,4,h+1,h>5?11:14);
  }
 }
}
