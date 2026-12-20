/* Native ICON2 score monitor. Each column is one 50 ms score slot. */
static char *players[4]={"ROBOT + ALARM","MANDOLIN","GUITAR","BASS + KIT"};
static int old_page=-1, old_head=-1;
static unsigned char notes[SCORE_TICKS];
static int instrument;
static draw_part()
{
 int page,head,i,n,x,y,c;
 char title[36];
 page=view.position/48;
 head=view.position%48;
 if (old_page==page && old_head==head) return;
 c=instrument==1?2:instrument==2?11:13;
 if (old_page!=page) {
  box(0,0,320,180,1);
  sprintf(title,"%d / %s",24+instrument,players[instrument]);
  label(13,9,title,c,3);
  for (i=0;i<48;++i) {
   x=16+i*6;
   if (!(i%4)) box(x,42,1,102,0);
   box(x,149,i%4?2:4,3,i%4?0:3);
   if (page*48+i>=SCORE_TICKS) continue;
   n=notes[page*48+i];
   if (!n) continue;
   y=139-(n-(72-instrument*12))*(instrument==1?4:8);
   if (y<40 || y>140) continue;
   box(x,y,6,4,c);
   if (!i || notes[page*48+i-1]!=n) box(x,y,2,4,3);
  }
  label(16,163,cue_scene[cue],3,1);
  memxcpy(screen_seg+2+180,0,my_ds(),canvas,28800U);
  old_page=page;
  old_head=-1;
 }
 if (old_head>=0) box(16+old_head*6,33,6,5,1);
 box(16+head*6,33,6,5,3);
 memxcpy(screen_seg+2+180,5280,my_ds(),canvas+5280,800);
 old_head=head;
}
