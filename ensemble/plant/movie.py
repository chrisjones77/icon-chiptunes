"""Use the offline mixer's exact canvas renderer for the full-mix movie."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,base64,subprocess as sp
here=Path(__file__).resolve().parent
grid='--grid' in sys.argv
base=here.parent/('build/grid' if grid else 'build/plant')
cap=base/'stage/build/capture'
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    page=b.new_page(offline=True)
    page.set_content('<canvas id="train" width="1600" height="240"></canvas>' if grid else '<canvas id="train" width="1344" height="324"></canvas>')
    page.add_script_tag(content=(here/'train.js').read_text()+'\nconst levels='+(base/'levels.json').read_text()+';')
    out=sp.Popen(['ffmpeg','-v','error','-y','-f','mjpeg','-framerate','20','-i','-','-c:v','libx264','-preset','veryfast','-crf','14','-pix_fmt','yuv420p',base/'train.mp4'],stdin=sp.PIPE)
    for k in range(0,3860 if grid else 3380,10):
        frames=page.evaluate("""k=>Array.from({length:10},(_,i)=>{
            const f=k+i-(train.width===1600?480:0);drawTrain(Math.max(0,f)/20,f<0?Array(10).fill(0):levels[Math.floor(f/2)]);
            return train.toDataURL('image/jpeg',.945).split(',')[1]
        })""",k)
        for f in frames:out.stdin.write(base64.b64decode(f))
    out.stdin.close()
    assert out.wait()==0
    b.close()
