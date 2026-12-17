import numpy as np,subprocess as sp
r=22050
def read(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',p,'-vn','-ac','1','-ar',str(r),'-f','f32le','-']),'<f4')
stem=read('../assets/Synth.mp3')
s=np.fromfile('build/score','u1')&127
t=np.arange(round(len(s)*.05*r))/r
source=np.interp((t-.047)*r,np.arange(len(stem)),stem,left=0,right=0)
frames=np.lib.stride_tricks.sliding_window_view(np.pad(source,(220,1800)),1540)[np.round(np.arange(len(s))*r*.05).astype(int)]
spec=abs(np.fft.rfft(frames*np.hanning(1540),4096))
bins=np.rint(440*2**((np.arange(100)-69)/12)*4096/r).astype(int)
peak=spec[:,bins[60]:bins[89]].max(axis=1)
active=peak>np.percentile(peak,95)*.2
ratio=spec[np.arange(len(s)),bins[s]]/(peak+.000001)
edges=np.r_[0,np.flatnonzero(np.diff((s==0)&active))+1,len(s)]
gaps=sorted([(z-a,round(a/20,2),round(z/20,2)) for a,z in zip(edges,edges[1:]) if active[a] and not s[a]],reverse=True)
if __name__=='__main__':
 print(len(stem)/r,active.sum(),(active&(s==0)).sum(),np.array(gaps[:10]))
 rows=[]
 for start in range(0,209):
  sl=slice(start*20,start*20+160); m=active[sl]; hit=s[sl]!=0
  if m.sum()>130:rows.append((round(float(ratio[sl][m&hit].mean()),2),start,int(np.sum(m&~hit))))
 print(sorted(rows)[:6],sorted(rows)[-4:])
