/* Two consecutive pairs per synchronous hop. The last station periodically
   reports its high water mark to the fileserver's application monitor. */
struct relay { int magic,lane,last,a,b,c,d; };
