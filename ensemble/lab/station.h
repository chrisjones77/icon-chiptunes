#include "relay.h"
static int view,peer;
static char route[]="WRBGH0";
static char stats[]="WRBGS0";

#ifdef GROOVE
#include "lights.h"
#endif
static show()
{
 if(!view) tank();
 else if(view==1) scope();
 else {
  status();
#ifdef GROOVE
  lights();
#else
  if(!u) {
   rect(6,85,148,9,0);
   rect(6,85,1+p*148/100,3,ink);
   rect(6,91,1+v[1]*148/100,2,7);
  }
  if(u==1) {
   rect(54,43,95,5,0);
   rect(54,43,1+p*94/100,5,ink);
  }
#endif
 }
}
static update()
{
 int i;
 p=(v[0]+v[1]+1)/2;
 phase=(phase+1+p/24)%4320;
 for(i=0;i<2;++i) {
  hist[i][f%64]=v[i];
  if(hi[i]<v[i]) hi[i]=v[i];
 }
}
static forward(m)
struct relay *m;
{
 struct relay ack;
 return send(peer,m,&ack,sizeof(ack))==peer &&
        ack.magic==m->magic && ack.lane==u && ack.last==m->last;
}
static run()
{
 int i,id,side,pending[2][16];
 struct reading m;
 struct relay packet;
 route[5]=stats[5]=service[5]='0'+u;
 for(i=0;i<2;++i) {
  bank[i]=alloc_segment(2402);
  if(!bank[i]) return 41;
  memxcpy(bank[i],0,my_ds(),movie_palette,32);
  f=-1;other=bank[i];
  if(!view) tank();
  else if(view==1) scope();
  else status();
 }
 if(view==2) peer=name_locate("WRBGTOP",1,sizeof(packet));
 else if(view==1) peer=name_locate(stats,42+u,sizeof(packet));
 else peer=name_locate(route,37+u,sizeof(packet));
 if(!peer || peer==-1) return 46;
 if(!name_attach(view==2?stats:(view?route:service),32+5*view+u)) return 43;
 if(!screen_open()) return 42;
 packet.magic=2701;packet.lane=u;
 for(f=0;f<826;++f) {
  if(!view) {
   while(rx[0]<=f || rx[1]<=f) {
    id=receive(0,&m,sizeof(m));
    if(!id || id==-1 || m.magic!=2176 || m.part<2*u || m.part>2*u+1 ||
       m.value<0 || m.value>99) return 44;
    side=m.part&1;
    if(m.seq!=rx[side] || m.seq>=f+16) return 45;
    pending[side][m.seq%16]=m.value;
    ++rx[side];
    reply(id,&m,sizeof(m));
   }
   v[0]=pending[0][f%16];v[1]=pending[1][f%16];
   if(f&1) {packet.c=v[0];packet.d=v[1];packet.last=f;}
   else {packet.a=v[0];packet.b=v[1];}
  } else {
   if(!(f&1)) {
    id=receive(0,&packet,sizeof(packet));
    if(!id || id==-1 || packet.magic!=2701 || packet.lane!=u ||
       packet.last!=f+1) return 47;
    reply(id,&packet,sizeof(packet));
    v[0]=packet.a;v[1]=packet.b;
   } else {v[0]=packet.c;v[1]=packet.d;}
   ++rx[0];++rx[1];
  }
  for(i=0;i<2;++i) {
   if(v[i]<0 || v[i]>99) return 48;
   tally(i,f,v[i]);
  }
  update();
  if(view && !(f&1)) continue;
  if(view) other=bank[(f/2)&1];
  else other=bank[f&1];
  show();
  out_word(HEADER,other);
  if((f&1) && (view!=2 || f%10==9 || f==825))
   if(!forward(&packet)) return 49;
 }
 return 0;
}
