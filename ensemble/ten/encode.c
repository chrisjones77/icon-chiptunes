/* Each 40-sample block chooses linear or differential PCM and a scale.
   Predictor resets every 50 ms. Select by squared reconstruction error. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
int main(int argc,char **argv){
    int count=atoi(argv[1]), steps[128]={0};
    int16_t x[40], y[40], saved[40];
    FILE *ref=fopen(argv[2],"wb");
    for(int k=1;k<128;k++)steps[k]=lround(pow(3700.,(k-1)/126.));
    for(int n=0;fread(x,2,40,stdin)==40;n++){
        static int prev;
        if(n%count==0)prev=0;
        double best=1e30;
        unsigned char out[16]={0};
        for(int mode=0;mode<2;mode++){
            int peak=0;
            for(int i=0;i<40;i++){
                int d=abs(x[i]-(mode?(i?x[i-1]:prev):0));
                if(d>peak)peak=d;
            }
            int mid=peak>7?1+lround(log(peak/7.)*126./log(3700.)):1;
            for(int k=mid>16?mid-16:0;k<=mid+5 && k<128;k++){
                int s=steps[k],p=prev;
                unsigned char codes[40];
                double loss=0;
                for(int i=0;i<40;i++){
                    int v=mode?p:0,d=x[i]-v;
                    int idx=s?(d+8*s)/(2*s):0;
                    if(idx<0)idx=0;
                    if(idx>7)idx=7;
                    p=v+(2*idx-7)*s;
                    if(p>32767 || p< -32768){loss=1e32;break;}
                    y[i]=p;
                    loss+=(double)(x[i]-p)*(x[i]-p);
                    if(loss>=best)break;
                    codes[i]=idx;
                }
                if(loss>=best)continue;
                best=loss;
                memcpy(saved,y,sizeof y);
                memset(out,0,16);
                out[0]=k+128*mode;
                for(int i=0;i<40;i++){
                    int b=1+3*i/8,shift=3*i%8;
                    out[b]|=codes[i]<<shift;
                    if(shift>5)out[b+1]|=codes[i]>>(8-shift);
                }
            }
        }
        if(best==1e30)return 2;
        prev=saved[39];
        fwrite(out,1,16,stdout);fwrite(saved,2,40,ref);
    }
    fclose(ref);
}
