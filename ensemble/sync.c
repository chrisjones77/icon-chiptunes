/* Quantum C, QNX 2. A private name on node 24 and three virtual circuits.
 * Count silent DMA transfers at 12500 Hz before launching the real ring. */
#define PROBES 6
#define TARGET 6000
struct beatmsg { int magic,role,seq,stamp; };
static int clockseg;
static count_samples()
{
 return 10000-in_word(0xF6C8);
}

static count_in()
{
 int old;
 old=ring_seg;
 ring_seg=clockseg;
 arm(0);
 ring_seg=old;
 io_out(0xF7E0,1);
}

static exchange()
{
 struct beatmsg m;
 int i,j,id,peer[4],a,b,rt,goal,best;
 m.magic=2345;
 m.role=part;
 m.seq=0;
 m.stamp=0;
 goal=TARGET;
 if (!part) {
  if (!name_attach("WRBGBAND",24)) return 11;
  for (i=1;i<=3;++i) peer[i]=0;
  for (i=1;i<=3;++i) {
   id=receive(0,&m,sizeof(m));
   /* Remote circuit IDs can have bit 15 set. */
   if (!id || id==-1 || m.magic!=2345 || m.role<1 || m.role>3 || peer[m.role]) return 12;
   peer[m.role]=id;
  }
  count_in();
  for (i=1;i<=3;++i) {
   m.role=i;
   m.seq=0;
   reply(peer[i],&m,sizeof(m));
   for (j=1;j<=PROBES;++j) {
    id=receive(peer[i],&m,sizeof(m));
    m.stamp=count_samples();
    if (id!=peer[i] || m.role!=i || m.seq!=j) return 13;
    reply(id,&m,sizeof(m));
    ++tx.probes;
   }
   if (receive(peer[i],&m,sizeof(m))!=peer[i] || m.seq!=PROBES+1) return 14;
  }
  if (count_samples()>TARGET-500) return 15;
  for (i=1;i<=3;++i) {
   m.role=i;
   reply(peer[i],&m,sizeof(m));
  }
 } else {
  for (i=0;i<200;++i) {
   id=name_locate("WRBGBAND",24,sizeof(m));
   if (id && id!=-1) break;
   set_timer(0,1,4);
  }
  if (!id || id==-1) return 21;
  if (send(id,&m,&m,sizeof(m))!=id || m.role!=part) return 22;
  count_in();
  best=10000;
  for (j=1;j<=PROBES;++j) {
   m.seq=j;
   a=count_samples();
   i=send(id,&m,&m,sizeof(m));
   b=count_samples();
   if (i!=id || m.seq!=j || m.magic!=2345) return 23;
   rt=b-a;
   if (rt<best) {
    best=rt;
    /* Estimate the remote epoch at the midpoint of the quickest exchange. */
    goal=TARGET+a+(rt+1)/2-m.stamp;
   }
   ++tx.probes;
  }
  tx.rtt=best;
  m.seq=PROBES+1;
  if (send(id,&m,&m,sizeof(m))!=id || m.role!=part || m.seq!=PROBES+1) return 24;
 }
 tx.goal=goal;
 if (goal<1 || goal>9500 || count_samples()>=goal) return 25;
 /* A failed sample clock must not leave a guest spinning. */
 a=get_ticks();
 while (count_samples()<goal) {
  if ((unsigned)(get_ticks()-a)>100) return 26;
 }
 return 0;
}

static ensemble()
{
 int i;
 clockseg=alloc_segment(1250);
 if (!clockseg) return 31;
 memset(block,0,sizeof(block));
 for (i=0;i<16;++i) memxcpy(clockseg,i*sizeof(block),my_ds(),block,sizeof(block));
 prime();
 set_timer(1,1,2400);
 i=exchange();
 io_out(0xF7E0,8);
 out_word(0xF6CA,4);
 if (!i) {
  arm(0);
  io_out(0xF7E0,9);
  running=1;
  tx.state=RUNNING;
 }
 set_timer(4,1,0);
 free_segment(clockseg);
 return i;
}
