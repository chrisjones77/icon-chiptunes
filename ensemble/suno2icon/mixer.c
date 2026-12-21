/* One ICON2, one ring. Recording streams share the score clock with MIDI attacks. */
struct track {
 struct event pending;
 struct lane voices[24];
 U16 hits,score,waves;
 unsigned char wave[6][256];
 FILE *stream;
};
static struct track states[CHANNELS], *cur;
static unsigned char raw[320];
static int bus;
static sampled(t)
unsigned t;
{
 int i,n;
 struct lane *l;
 if(!t) read_event();
 while(cur->pending.tick==t){
  for(i=0;i<24 && cur->voices[i].left;++i);
  if(i==24 || cur->hits>=5000){badscore=1;return;}
  l=cur->voices+i;
  l->left=cur->pending.length;
  l->dest=cur->pending.at;
  l->phase=(unsigned)cur->pending.key*widths[bus];
  l->level=cur->pending.velocity;
  ++cur->hits;
  read_event();
 }
 for(i=0;i<24;++i){
  l=cur->voices+i;
  if(!l->left)continue;
  n=320-l->dest;
  if(l->left<n)n=l->left;
  memxcpy(my_ds(),raw,cur->waves,l->phase,n);
  sample_mix(block+l->dest,raw,n,l->level);
  l->left-=n;l->phase+=n;l->dest=0;
 }
}
static mix(t)
unsigned t;
{
 int i,k,*lut;
 memset(block,0,sizeof(block));
 attacks=0;
 for(k=0;k<sizes[part];++k){
  cur=states+k;
  bus=base[part]+k;
  if(cur->stream){
   if(fread(raw,1,320,cur->stream)!=320){badscore=1;return;}
   lut=tables[bus];
   for(i=0;i<320;++i)block[i]+=lut[raw[i]];
  }else{
   instrument=voices[bus];
   if(cur->waves)sampled(t);
   else perform(t);
   attacks+=cur->hits;
  }
 }
}
static prepare()
{
 int k;
 for(k=0;k<sizes[part];++k){
  cur=states+k;
  bus=base[part]+k;
  if(tables[bus]){
   cur->stream=fopen(files[bus],"r");
   if(!cur->stream)return 51;
  }else{
   if(!load_bank(files[bus],&cur->score,bytes[bus]))return 52;
   if(widths[bus]){
    if(!load_bank(samples[bus],&cur->waves,wbytes[bus]))return 53;
   }else{
    instrument=voices[bus];
    patches();
   }
  }
 }
 return 0;
}
static cleanup()
{
 int k;
 for(k=0;k<sizes[part];++k){
  cur=states+k;
  if(cur->stream)fclose(cur->stream);
  if(cur->score)free_segment(cur->score);
  if(cur->waves)free_segment(cur->waves);
 }
}
