"""Reassemble six recorded ICON2 framebuffers. The artwork is used only for verification."""
from pathlib import Path
import base64,json,sys,subprocess as sp
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'ten'))
import render as band
native='--native' in sys.argv
wall=root/('build/opera' if native else 'build/wall')
cap=band.cap=wall/'stage/build/capture'
ff=['ffmpeg','-y','-v','error']
def verify():
    first=band.check(probes=3,followers=15)
    assert len(first)==16
    if native:
        frames=826
        stride=4
        sp.run([wall/'compare',*(cap/f'{i}.tile' for i in range(26,32))],check=True)
    else:
        reference=np.load(wall/'tiles.npz')
        packed=reference['packed']
        expected=reference['colors']
        frames=len(packed)
        stride=int(reference['stride'])
    tiles=[]
    times=[]
    for i in range(6):
        node=i+26
        path=cap/f'r{node}'
        sp.run([root.parents[1]/'icon-emu/target/release/icon-cli','disk',cap/'results.img','get','/pipe/'+path.name,path],check=True,stdout=sp.DEVNULL)
        line=path.read_bytes().replace(b'\x1e',b'\n').decode()
        with (cap/'receipt.txt').open('a') as f:f.write(line)
        print(line.strip(),flush=True)
        assert f'VIDEO {node} frames={frames} probes=3' in line and 'error=0' in line
        rec=np.fromfile(cap/f'{node}.tile',dtype=[('us','<u8'),('palette','<u2',16),('fb','u1',(240,160))])
        assert len(rec)==frames and np.all(np.diff(rec['us'].astype('i8'))>0)
        if native:
            assert np.all(rec['palette']==rec[0]['palette'])
            assert len(set(rec[0]['palette']))==16
        else:
            palette=((rec['palette'][:,:,None]>>np.array([4,8,12]))&15)*17
            assert np.all(palette==expected)
            x=(i%3)*160;y=(i//3)*240
            difference=np.sum(rec['fb']!=packed[:,y:y+240,x:x+160],axis=(1,2))
            print(node,'mismatches',np.count_nonzero(difference),flush=True)
            assert not np.any(difference)
        tiles.append(rec)
        times.append(rec['us'])
    gaps=np.ptp(np.array(times,dtype='i8'),axis=0)
    report=dict(frames=frames,tiles=len(tiles),total_checked=frames*len(tiles),stride=stride,start_spread_us=int(np.ptp(first)),page_spread_us=dict(median=float(np.median(gaps)),max=int(max(gaps)),p95=float(np.percentile(gaps,95))))
    # Compare each flip to that board's own observed DMA start.
    dt=np.array(times,dtype='i8')-np.array(first[10:])[:,None]
    delta=dt-np.arange(frames)*report['stride']*50000
    report['deadline_error_us']=[dict(node=i+26,first=int(row[0]),last=int(row[-1]),max_abs=int(np.abs(row).max())) for i,row in enumerate(delta)]
    print(report,flush=True)
    (cap/'video-check.json').write_text(json.dumps(report,indent=2))
    return first,tiles
def video(tiles):
    # Sample the live page from each workstation at 20 Hz. No frame realignment.
    encoder=sp.Popen(ff+['-f','rawvideo','-pix_fmt','rgb24','-s','960x480','-framerate','20','-i','-','-an','-vf','scale=1920:1080:flags=neighbor,setsar=1','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','14',cap/'display.mp4'],stdin=sp.PIPE)
    indices_shown=[-1]*6
    rgb=np.zeros((480,960,3),dtype="uint8")
    for f in range(169*20):
        us=f*50000
        for i,rec in enumerate(tiles):
            n=np.searchsorted(rec['us'],us,side='right')-1
            # Hold the opening/closing picture over the silent count-in and tail.
            n=max(0,n)
            if indices_shown[i]==n:continue
            indices_shown[i]=n
            frame=rec[n]
            palette=(((frame['palette'][:,None]>>np.array([4,8,12]))&15)*17).astype('uint8')
            fb=frame['fb']
            indices=np.stack([fb&15,fb>>4],axis=2).reshape(240,320)
            x=i%3*320;y=i//3*240
            rgb[y:y+240,x:x+320]=palette[indices]
        if f in (0,952,2250,2830):
            Image.fromarray(rgb).resize((960,540),0).save(cap/f'frame{f}.png')
        encoder.stdin.write(rgb.tobytes())
    encoder.stdin.close()
    assert encoder.wait()==0
    src=['-i',cap/'display.mp4','-i',cap/'Pipe-Ten.wav']
    sound=['-c:a','aac','-ar','44100','-b:a','192k','-movflags','+faststart']
    sp.run(ff+src+['-c:v','copy']+sound+[cap/'Pipe-Continuous.mp4'],check=True)
    layout=[]
    for i in range(6):
        layout.append(f'[v{i}]crop=640:540:{640*(i%3)}:{540*(i//3)},scale=632:532:flags=neighbor,pad=640:540:4:4:color=0x070b10[p{i}]')
    graph='[0:v]split=6'+''.join(f'[v{i}]' for i in range(6))+';'+';'.join(layout)+';'+''.join(f'[p{i}]' for i in range(6))+'xstack=inputs=6:layout=0_0|640_0|1280_0|0_540|640_540|1280_540,setsar=1[wall]'
    sp.run(ff+src+['-filter_complex',graph,'-map','[wall]','-map','1:a','-c:v','libx264','-crf','15','-preset','veryfast']+sound+[cap/'Pipe-Wall.mp4'],check=True)
def console(customize=None,name="Pipe-Wall.html"):
    def embed(p):return base64.b64encode(p.read_bytes()).decode()
    data=json.loads((cap/'mix.json').read_text())
    for i,t in enumerate(data['roles']):t['file']=embed(cap/f'{i}.flac')
    s=(root/'ten/console.html').read_text()
    s=s.replace('Ten ICON2s','Six-screen wall').replace('10 ICON2','16 ICON2').replace('@@SPREAD@@',str(data['spread_us']))
    s=s.replace('Each side screen shows one ICON2’s recorded output. The centre plays the original SCADA pixel film.', 'Six ICON2s draw the wall. Click a display to enlarge it, then click again to return.')
    s=s.replace('<video muted','<div id="wall"><video muted').replace('</video>','</video><div id="panels"></div></div><nav><small>VIDEO &nbsp; 3 × 2</small><button id="lines" aria-pressed="true">Bezels</button><button id="wide">Whole wall</button><small id="node">NODES 26–31</small></nav>')
    s=s.replace('</style>','''#wall{position:relative;overflow:hidden;aspect-ratio:16/9;background:black}
#wall video{pointer-events:none;transform-origin:0 0;border:0}
#panels{position:absolute;inset:0;display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(2,1fr)}
#panels button{min-width:0;background:none;border:3px solid #070b10;border-radius:0;padding:0}
#panels.plain button,#panels.close button{border:0}
#panels button:hover{box-shadow:inset 0 0 0 2px var(--cool)}
#panels.close{display:block}
#panels.close button{display:none}
#panels.close button.chosen{display:block;width:100%;height:100%}
#wall:fullscreen{margin:auto;width:min(100vw,177.7778vh);height:min(100vh,56.25vw)}
</style>''')
    s=s.replace("$('#screen').onclick=()=>video.requestFullscreen?video.requestFullscreen():video.webkitEnterFullscreen?.();",'''const panels=$('#panels'), wall=$('#wall');
let chosen=-1;
function focusNode(n){
 chosen=n;
 panels.classList.toggle('close',n>=0);
 Array.from(panels.children).forEach((button,i)=>{
  button.classList.toggle('chosen',i===n);
  button.setAttribute('aria-label',i===n?'Return to wall':'Enlarge node '+(26+i));
 });
 video.style.transform=n<0?'none':'translate('+(-100*(n%3))+'%,'+(-100*Math.floor(n/3))+'%) scale(3,2)';
 $('#node').textContent=n<0?'NODES 26–31':'NODE '+(26+n);
}
for(let i=0;i<6;i++){
 const button=document.createElement('button');
 button.onclick=()=>focusNode(chosen===i?-1:i);
 panels.append(button);
}
focusNode(-1);
$('#wide').onclick=()=>focusNode(-1);
$('#lines').onclick=()=>{focusNode(-1);$('#lines').setAttribute('aria-pressed',!panels.classList.toggle('plain'))};
$('#screen').onclick=()=>wall.requestFullscreen?wall.requestFullscreen():video.webkitEnterFullscreen?.();''')
    if native:
        s=s.replace('Six-screen wall','Native ICON2 stage').replace('Six ICON2s draw the wall.', 'Six ICON2s draw the plant live in QNX from the score.')
        import html
        cues=json.loads((wall/'chapters.json').read_text())
        start=max(data['first_us'][10:])/1e6
        options=[]
        for i,cue in enumerate(cues,1):
            when=start+((cue['tick']+3)//4)*.2+.1
            options.append(f'<option value="{when:.3f}" data-note="{html.escape(cue["action"])}">{i:02} · {html.escape(cue["name"])}</option>')
        select='<nav><label for="chapter">R02 SCENES</label><select id="chapter" style="max-width:100%;background:#162639;color:white;padding:8px"><option value="">Choose a scene</option>'+''.join(options)+'</select></nav><p id="note" aria-live="polite"></p>'
        s=s.replace('<nav class="rule">',select+'<nav class="rule">')
        s=s.replace('seek.oninput=',"""$('#chapter').onchange=function(){
          if(this.value) jump(+this.value);
          $('#note').textContent=this.selectedOptions[0].dataset.note||'';
        };
        video.addEventListener('timeupdate',()=>{
          const box=$('#chapter');
          let i=box.options.length-1;
          while(i>0 && +box.options[i].value>video.currentTime+.099) i--;
          if(box.selectedIndex!==i){
            box.selectedIndex=i;
            $('#note').textContent=box.options[i].dataset.note||'';
          }
        });
        seek.oninput=""")
    if customize:s=customize(s)
    (cap/name).write_text(s.replace('@@WALL@@',embed(cap/'display.mp4')).replace('@@STEMS@@',json.dumps(data['roles'])))
if __name__=='__main__':
    if '--console' not in sys.argv:
        first,tiles=verify()
        band.audio(first)
        video(tiles)
    console()
