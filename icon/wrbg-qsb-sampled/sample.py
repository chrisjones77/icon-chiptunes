"""Create a 12.5 kHz signed square-root companded stream from the three Suno stems."""
from pathlib import Path
import numpy as np,subprocess
from scipy.signal import butter,sosfilt
rate=12500
def stem(name):
 raw=subprocess.check_output(['ffmpeg','-v','error','-i','assets/'+name+'.mp3','-ac','1','-ar',str(rate),'-f','f32le','-'])
 x=np.frombuffer(raw,'<f4')
 print(name,len(x),np.std(x),max(abs(x)))
 return np.pad(x,(round(.047*rate),6250))[:4329*625].astype(float)
s,k,b=map(stem,('Synth','Keyboard','Bass'))
def filt(x,hz,kind):
 return sosfilt(butter(2,hz,kind,fs=rate,output='sos'),x)
def level(x):return x/np.std(x)
mix=level(filt(s,85,'highpass'))+.33*level(filt(k,190,'highpass'))+.55*level(filt(filt(b,36,'highpass'),550,'lowpass'))
mix*=.86/np.max(abs(mix))
mix[-625:]*=np.linspace(1,0,625)
codes=np.rint(127*np.sign(mix)*np.sqrt(abs(mix))).astype(int)+128
np.pad(codes,(0,3*625),constant_values=128).astype('u1').tofile('build/music')
x=np.arange(-128,128)/127
lut=np.rint(x*abs(x)*30000).astype(int)
Path('build/synth.h').write_text('static int expand[]={\n'+',\n'.join(','.join(map(str,line)) for line in lut.reshape(-1,16))+'};\n')
print(np.std(mix),np.std(mix-lut[codes]/30000))
