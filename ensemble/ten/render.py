"""Render the ten actual DACs and screens with the archived pixel film in the centre."""
import base64,json,sys,subprocess as sp,re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.signal import resample_poly,correlate,lfilter
here=Path(__file__).resolve().parent
root=here.parent
synth='--synth' in sys.argv
base=root/('build/synth' if synth else 'build/ten')
cap=base/'take/build/capture'
art=root.parent/'icon/wrbg-pipe-release'
roles=json.loads((base/'score.json').read_text())
rate=22050
ff=['ffmpeg','-v','error','-y']
colors=['#77ee88','#ee66cc','#44dddd','#ffcc55','#ff6677','#ddaa77','#719bff','#77ee88','#ee66cc','#44dddd']
def check(probes=4,followers=9):
    t=(cap/'clock.txt').read_text()
    first,last=map(json.loads,re.search(r'start (\[.*?\]) last (\[.*?\])',t).groups())
    for i,role in enumerate(roles):
        path=cap/('r'+str(role['node']))
        sp.run([root.parents[1]/'icon-emu/target/release/icon-cli','disk',cap/'results.img','get','/pipe/'+path.name,path],check=True,stdout=sp.DEVNULL)
        line=path.read_bytes().replace(b'\x1e',b'\n').decode()
        print(line.strip())
        assert f"NODE {role['node']} ticks=3304 probes={probes if i else followers*probes} " in line and 'error=0' in line and f"notes={role.get('events',0)} " in line
        t+=line
    (cap/'receipt.txt').write_text(t)
    assert min(first)>0 and np.ptp(first)<2000
    return first
def audio(first):
    stems=[]
    for i,role in enumerate(roles):
        x=np.fromfile(cap/f"{role['node']}.f32",'<f4')
        y=np.fromfile(base/(f'oracle{i}.pcm' if synth else f'ref{i}.pcm' if i<2 else f'midi{i}.pcm'),'<i2').astype(float)
        assert len(x)>=168*rate and np.isfinite(x).all() and x.std()>.0001
        # Filter the codec preview like the emulator speaker. Measure only.
        ref=lfilter([1,-1],[1,-.995],resample_poly(y,441,128))
        a=round(first[i]*rate/1e6)
        out=[]
        for lo in range(0,165,5):
            hi=lo+5
            segment=ref[lo*rate:hi*rate]
            if segment.std()<ref.std()*.05: continue
            region=x[a+lo*rate-400:a+hi*rate+400]
            assert region.std()>1e-9, (role['name'],lo)
            c=correlate(region,segment,mode='valid',method='fft')/np.sqrt(np.sum(segment**2)*np.sum(region**2))
            out.append([round(float(c.max()),4),int(c.argmax())-400,lo])
        role['match_and_lag_samples']=out
        print(role['name'],len(out),np.percentile(out,[0,50,100],axis=0).tolist(),flush=True)
        assert out and min(r[0] for r in out)>.60 and np.median([r[0] for r in out])>.75
        stems.append(x)
    n=min(map(len,stems))
    assert max(map(len,stems))-n<=2
    raw=np.array([x[:n] for x in stems])
    pan=np.array([0,-.24,.27,-.34,.48,0,.02,.38,-.48,-.15])
    # Restore relative stem levels and give quieter instrumental lines some room.
    level=np.array([1.1,.9,.94,.95,1.6,1.04,.96,1.35,1.35,1.13])/np.array([r['scale'] for r in roles])
    if synth:level=1/np.array([r['scale'] for r in roles])
    matrix=level[:,None]*np.sqrt(np.column_stack((1-pan,1+pan)))
    stereo=raw.T@matrix
    gain=.82/np.abs(stereo).max()
    assert np.max(np.abs(raw)*matrix.max(axis=1)[:,None])*gain<1
    mix=(stereo*gain).astype('<f4')
    sp.run(ff+['-f','f32le','-ar',str(rate),'-ac','2','-i','-','-c:a',*(['flac','-sample_fmt','s32',cap/'band.flac'] if synth else ['pcm_s24le',cap/'Pipe-Ten.wav'])],input=mix.tobytes(),check=True)
    for i,x in enumerate(raw):
        m=matrix[i].max()
        roles[i].update(pair=(matrix[i]/m).tolist(),gain=float(m*gain),color=colors[i])
        sp.run(ff+['-f','f32le','-ar',str(rate),'-ac','1','-i','-','-sample_fmt','s16',cap/f'{i}.flac'],input=(x*m*gain).astype('<f4').tobytes(),check=True)
    (cap/'mix.json').write_text(json.dumps(dict(first_us=first,spread_us=int(np.ptp(first)),delay_samples=[0]*10,roles=roles),indent=2))
    return mix
def film(mix,first):
    w,h=1920,1080
    film=np.load(art/'build/reference-frames.npz')
    frames=film['packed'].reshape(-1,180,160)
    pixels=film['palette'][np.stack([frames&15,frames>>4],axis=-1).reshape(-1,180,320)].astype('uint8')
    ticks=film['ticks']
    chapters=json.loads((art/'assets/timeline.json').read_text())['chapters']
    ivory='#edfff4';teal='#52e1d5';muted='#87a7bf'
    template=Image.new('RGB',(w,h),'#050f1d')
    mono='/System/Library/Fonts/Menlo.ttc'
    bold='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    fonts={}
    def text(d,x,y,s,size,color=ivory,font=mono,anchor='lm'):
        if (font,size) not in fonts:fonts[font,size]=ImageFont.truetype(font,size)
        d.text((x,y),s,font=fonts[font,size],fill=color,anchor=anchor)
    d=ImageDraw.Draw(template)
    for i in range(10):
        x=26 if i<5 else 1590
        y=24+(i%5)*209
        d.rectangle((x-2,y-2,x+305,y+195),outline='#294055',width=2)
    text(d,366,52,'W A S I   R I V E R   B L U E G R A S S',25,teal)
    text(d,1554,52,'QNX 2   /   ARCNET   /   10 × ICON2',23,muted,anchor='rm')
    text(d,362,120,'THE PIPE SAYS WHO?',75,ivory,bold)
    d.rounded_rectangle((1262,88,1554,146),radius=7,fill='#193242')
    text(d,1408,118,'SCADA CHIPTUNE',29,'#ffce68',mono,'mm')
    d.rectangle((357,177,1562,856),outline='#35576b',width=3)
    mono_mix=mix.mean(axis=1)
    peaks=np.array([np.max(np.abs(x)) for x in np.array_split(mono_mix,297)])
    levels=np.rint(np.sqrt(peaks/peaks.max())*46).astype(int)
    for i,amp in enumerate(levels):
        x=366+4*i
        d.line((x,993-amp,x,993+amp),fill='#2f5066',width=2)
    passed=template.copy()
    d=ImageDraw.Draw(passed)
    for i,amp in enumerate(levels):
        x=366+4*i
        d.line((x,993-amp,x,993+amp),fill=teal,width=2)
    src=sp.Popen(ff+['-i',cap/'wall.mp4','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
    enc=sp.Popen(ff+['-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','15','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','veryfast',cap/'display.mp4'],stdin=sp.PIPE)
    last=-1
    for frame in range(169*15):
        buf=src.stdout.read(640*1200*3)
        panels=Image.frombytes('RGB',(640,1200),buf)
        im=template.copy()
        for i in range(10):
            x=320*(i//5);y=240*(i%5)
            tile=panels.crop((x,y,x+320,y+240))
            im.paste(tile.resize((304,194),0),(26 if i<5 else 1590,24+i%5*209))
        sec=frame/15-first[0]/1e6
        idx=max(0,np.searchsorted(ticks,sec*20,side='right')-1)
        if idx!=last:
            picture=Image.fromarray(pixels[idx]).resize((1200,675),0)
            last=idx
        im.paste(picture,(360,180))
        d=ImageDraw.Draw(im)
        chapter=max(i for i,c in enumerate(chapters) if c['start']<=max(0,sec))
        msg='ARCNET COUNT-IN' if sec<0 else chapters[chapter]['scene'].upper() if sec<165.2 else 'END OF TRANSMISSION'
        text(d,366,904,f'{chapter+1:02}   /   '+msg,30,teal)
        pos=int(max(0,min(165,sec)))
        text(d,1554,904,f'{pos//60}:{pos%60:02}  /  2:45',30,ivory,anchor='rm')
        edge=366+int(1188*frame/(169*15))
        im.paste(passed.crop((366,940,edge,1046)),(366,940))
        d.line((edge,940,edge,1046),fill=ivory,width=3)
        if frame in (48,717,1350,2100): im.resize((960,540)).save(cap/f'still{frame}.png')
        enc.stdin.write(im.tobytes())
    src.stdout.close();enc.stdin.close()
    assert src.wait()==0 and enc.wait()==0
    sp.run(ff+['-i',cap/'display.mp4','-i',cap/'Pipe-Ten.wav','-c:v','copy','-c:a','aac','-ar','44100','-b:a','192k','-movflags','+faststart',cap/'Pipe-Ten.mp4'],check=True)
def console():
    def embed(p):return base64.b64encode(p.read_bytes()).decode()
    tracks=json.loads((cap/'mix.json').read_text())['roles']
    for i,t in enumerate(tracks):t['file']=embed(cap/f'{i}.flac')
    html=(here/'console.html').read_text().replace('@@SPREAD@@',str(json.loads((cap/'mix.json').read_text())['spread_us'])).replace('@@WALL@@',embed(cap/'display.mp4')).replace('@@STEMS@@',json.dumps(tracks))
    (cap/'Pipe-Ten-Mixer.html').write_text(html)
if __name__=='__main__':
    if '--console' not in sys.argv:
        first=check()
        mix=audio(first)
        if '--audio' in sys.argv:sys.exit()
        film(mix,first)
    console()
