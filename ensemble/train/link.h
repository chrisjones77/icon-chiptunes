/* Native QNX VC payload, eight bytes. One source slot per musician. */
struct reading {int magic,part,seq,value;};
static char service[]="WRBGU0";
static unsigned digest[2];
static int sent,remote;
static tally(i,seq,v)
int i,seq,v;
{
 digest[i]=(digest[i]*33U)^(seq*101U+v);
}
#ifdef MUSICIAN
static connect_unit()
{
 int i;
 service[5]='0'+part/2;
 for(i=0;i<8;++i) {
  remote=name_locate(service,32+part/2,sizeof(struct reading));
  if(remote && remote!=-1) return 1;
  set_timer(0,1,3);
 }
 return 0;
}
static publish(n,v)
int n,v;
{
 struct reading m,r;
 m.magic=2176;m.part=part;m.seq=n;m.value=v;
 if(send(remote,&m,&r,sizeof(m))!=remote) return 0;
 if(r.magic!=2176 || r.seq!=n || r.part!=part || r.value!=v) return 0;
 tally(0,n,v);
 ++sent;
 return 1;
}
#endif
