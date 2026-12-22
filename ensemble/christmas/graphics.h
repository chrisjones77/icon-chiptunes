static pixel(x,y,c)
int x,y,c;
{
 unsigned char *p;
 int shift;
 p=canvas+(unsigned)(y>=199?y-199:y)*160+x/2;
 shift=(x&1)*4;
 *p=(*p & ~(15<<shift)) | (c<<shift);
}

static box(x,y,w,h,c)
int x,y,w,h,c;
{
 int i,j,end;
 unsigned char *p;
 for (j=y;j<y+h;++j) {
  i=x;
  end=x+w;
  while (i<end && (i&1)) pixel(i++,j,c);
  p=canvas+(unsigned)(j>=199?j-199:j)*160+i/2;
  memset(p,c*17,(end-i)/2);
  i+=((end-i)/2)*2;
  while (i<end) pixel(i++,j,c);
 }
}

static label(x,y,s,c,scale)
int x,y,c,scale;
char *s;
{
 int k,a,b;
 while (*s && x+5*scale<=312) {
  for (k=0;glyph_keys[k] && glyph_keys[k]!=*s;++k) ;
  if (glyph_keys[k])
   for (b=0;b<7;++b)
    for (a=0;a<5;++a)
     if (glyphs[k][b] & (16>>a)) {
      if (scale==1) pixel(x+a,y+b,c);
      else box(x+a*scale,y+b*scale,scale,scale,c);
     }
  x+=6*scale;
  ++s;
 }
}

static rows(top,height)
int top,height;
{
 unsigned start;
 start=(unsigned)top*160;
 memxcpy(screen_seg+2,start,my_ds(),canvas+(unsigned)(top>=199?top-199:top)*160,(unsigned)height*160);
}

/* F708 addresses a 16-word BGR palette followed by packed pixel pairs. */
static screen_open()
{
 int y;
 if (machine_kind()!=3) return 0;
 console_mode=io_in(DISPLAY)&0x3f;
 if ((console_mode&7)!=0) return 0;
 console_seg=in_word(HEADER);
 screen_seg=alloc_segment(2560);
 if (!screen_seg) return 0;
 memxcpy(screen_seg,0,my_ds(),movie_palette,32);
 memset(canvas,0,sizeof(canvas));
 for (y=0;y<240;++y) memxcpy(screen_seg+2,(unsigned)y*160,my_ds(),canvas,160);
 out_word(HEADER,screen_seg);
 io_out(DISPLAY,0x25);
 return 1;
}

static screen_close()
{
 io_out(DISPLAY,0);
 out_word(HEADER,console_seg);
 io_out(DISPLAY,console_mode);
 free_segment(screen_seg);
}
