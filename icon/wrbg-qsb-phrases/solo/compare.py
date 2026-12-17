from inspect_lead import *
from pathlib import Path
import base64,re,json,mido
from scipy.io.wavfile import write
out=Path('dist')
info=json.load(open('build/verification.json'))
assert 'notes=790 underruns=0' in info['guest'] and 'joined=1 faults=0' in info['guest']
raw=np.fromfile('build/speaker.f32','<f4')
lead=np.interp((t*info['clock_scale']+info['onset_offset'])*r,np.arange(len(raw)),raw)
for a,b in [(30.55,33.05),(44.75,46.9)]:
 sl=slice(round((a+.02)*r),round((b-.02)*r))
 print(a,b,'peak lead',abs(lead[sl]).max(),'stem RMS',np.std(source[sl]))
 assert abs(lead[sl]).max()<.001
def match(x):
 log=sp.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(r),'-ac','1','-i','-','-af','ebur128','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True).stderr.decode()
 L=float(re.findall(r'I:\s+([-\d.]+) LUFS',log)[-1]);print('LUFS',L)
 return x*10**((-20-L)/20)
takes=np.stack([match(source),match(lead)])
pcm=np.rint(takes*29000/abs(takes).max()).astype('<i2')
for name,x in zip(['Suno-Synth','ICON2-Lead'],pcm):write(out/(name+'.wav'),r,x)
write(out/'Split.wav',r,pcm.T)
clips=[]
for a in (26,39,169):
 for x in pcm[:,a*r:(a+8)*r]:
  y=x.astype(float);y[:220]*=np.linspace(0,1,220);y[-220:]*=np.linspace(1,0,220)
  clips.extend([y,np.zeros(r//2)])
write(out/'Synth-then-Lead.wav',r,np.concatenate(clips).astype('<i2'))
time=.327
notes=[]
for m in mido.MidiFile('../assets/Synth.mid'):
 time+=m.time
 if m.type=='note_on' and m.velocity:
  i=round(time*20);notes.append([i,i+1,m.note])
lanes=[notes,json.load(open('../build/parts.json'))['Synth']]
for a,b in [(26.15,27.95),(30.55,33.05),(44.75,46.9),(164.2,165.55)]:
 print(a,b,sum(a<=i/20<b and 60<=p<=88 for i,j,p in notes))
h=Path('../player.template').read_text()
for a,b in [('A/B/C','Solo A/B'),('All three','Both'),('Suno original','Suno Synth'),('First trio','ICON2 lead'),('<button id=c aria-pressed=false>C　Phrase trio</button>',''),('jump(39)','jump(26)">0:26</button><button onclick="jump(39)'),('pos=39,anchor=39','pos=26,anchor=26'),('value=39','value=26'),('0:39 /','0:26 /'),('height=476','height=320'),('both ICON lead scores','the ICON lead score'),('Synth MIDI candidates from C4 to E6','all Synth MIDI onsets, including those below C4'),('createChannelSplitter(3)','createChannelSplitter(2)'),('length:3','length:2'),('createBuffer(3,samples.length/3','createBuffer(2,samples.length/2'),('k<3','k<2'),("$('c').onclick=()=>choose(2);",''),("'First trio','Phrase trio'","'ICON2 lead'"),('(p-60)*4.6','(p-22)*2.0'),('216.432','216.45'),('216.43','216.449'),('208.432','208.45')]:
 h=h.replace(a,b)
h=re.sub('<p>Listen for.*?</p>','<p>At 0:26 the lead has several rests. At 0:39 listen for six E♭4 attacks, followed by a gap at 0:44.75. At 2:49 compare a busier phrase. The Suno Synth contains multiple pitches at once. ICON2 plays one at a time.</p>',h)
h=h.replace('for(const [a,b,p] of lanes[k]){','''for(const [a,b,p] of lanes[k]){
     pen.fillStyle=k===1?'#88eed6':p<60?'#94a7bc':'#f4ca81';''').replace('including those below C4','with notes below C4 in grey')
(out/'Compare.html').write_text(h.replace('NOTEDATA',json.dumps(lanes)).replace('WAVEDATA',base64.b64encode(pcm.tobytes()).decode()))
