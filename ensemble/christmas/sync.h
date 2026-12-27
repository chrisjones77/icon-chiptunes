static load_bank(path,seg,bytes)
char *path;
unsigned *seg,bytes;
{
 unsigned char block[512];
 unsigned at,count;
 FILE *f;
 *seg=alloc_segment((bytes+15U)/16);
 if (!*seg) return 0;
 f=fopen(path,"r");
 if (!f) return 0;
 for (at=0;at<bytes;at+=count) {
  count=bytes-at;
  if (count>sizeof(block)) count=sizeof(block);
  if (fread(block,1,count,f)!=count) { fclose(f); return 0; }
  memxcpy(*seg,at,my_ds(),block,count);
 }
 fclose(f);
 return 1;
}

static arm(offset)
unsigned offset;
{
 long address;
 address=(long)ring_seg*16L+(long)offset*2L;
 out_word(0xF6C0,(unsigned)address);
 out_word(0xF6C2,(unsigned)(address>>16));
 out_word(0xF6C8,WORDS*2-offset);
 out_word(0xF6CA,0x76A7);
}

/* Quantum C, QNX 2. A private name on node 24 and 11 virtual circuits.
 * Count silent DMA transfers at 6400 Hz before launching the real ring. */
#define PROBES 4
#define TARGET 8100
struct beatmsg { int magic,role,seq,stamp; };
static int clockseg;
static count_samples()
{
 return 20480-in_word(0xF6C8);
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
 int i,j,id,peer[12],a,b,rt,goal,best;
 m.magic=2345;
 m.role=part;
 m.seq=0;
 m.stamp=0;
 goal=TARGET;
 if (!part) {
  if (!name_attach("SUNOBAND",24)) return 11;
  for (i=1;i<=11;++i) peer[i]=0;
  for (i=1;i<=11;++i) {
   id=receive(0,&m,sizeof(m));
   /* Remote circuit IDs can have bit 15 set. */
   if (!id || id==-1 || m.magic!=2345 || m.role<1 || m.role>11 || peer[m.role]) return 12;
   peer[m.role]=id;
  }
  count_in();
  for (i=1;i<=11;++i) {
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
  for (i=1;i<=11;++i) {
   m.role=i;
   reply(peer[i],&m,sizeof(m));
  }
 } else {
  for (i=0;i<2400;++i) {
   id=name_locate("SUNOBAND",24,sizeof(m));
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
 if (goal<1 || goal>9000 || count_samples()>=goal) return 25;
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
 clockseg=screen_seg;
 if (!clockseg) return 31;
 memset(block,0,sizeof(block));
 for (i=0;i<64;++i) memxcpy(clockseg,i*sizeof(block),my_ds(),block,sizeof(block));
 prime();
 set_timer(1,1,24000);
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
 /* Inactive page is reused for video after the silent count. */
 return i;
}
