"""Single-file 32-cell viewer. Audio is unmodified and starts after the boot reel."""
from take import *
import re
def customize(s):
    s=plant.customize(s)
    names=['Title',1,'ARCNET','Coordinator','Transport','Scene','MIDI','Mix']+[None]*16+['Launch log']+[None]*5+['Page flips','Start timing']
    for i,k in enumerate(cells):names[k]=ids[i]
    js='const rects='+json.dumps([[i%8*320,i//8*240,320,240,n] for i,n in enumerate(names) if n!=None])+';'
    a=s.index('const rects=')
    s=s[:a]+js+s[s.index('let chosen=',a):]
    s=s.replace("const [x,y,w,h,id]=rects[n],s=1080/h","const [x,y,w,h,id]=rects[n],s=960/h")
    for x,y in [('1920-x-w','2560-x-w'),('1080-y-h','960-y-h'),('/19.2','/25.6'),('/10.8','/9.6'),('960-(x+w/2)','1280-(x+w/2)')]:s=s.replace(x,y)
    s=s.replace("'Enlarge node '+rects[i][4]","'Enlarge '+(typeof rects[i][4]==='number'?'node ':'')+rects[i][4]").replace("'NODE '+id","(typeof id==='number'?'NODE ':'')+id").replace('16 DISPLAYS','8 × 4 GRID')
    s=s.replace('width="1344" height="324"','width="1600" height="240"')
    s=s.replace('</style>','''#wall,#wall video{aspect-ratio:8/3}
#train,#zones{width:62.5%;left:12.5%;height:25%;top:75%}
#zones button{border:2px solid #070b10}
#panels.plain~#zones button{border-color:transparent}
#wall:fullscreen{width:min(100vw,266.66667vh);height:min(100vh,37.5vw)}
main{display:block}aside{margin-top:24px}#strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,325px),1fr));gap:6px}
#wall video{object-fit:fill}
</style>''')
    s=s.replace('const t=position(),idx=', 'const now=position(),t=Math.max(0,now-24),idx=').replace('v*gains[i]', 'now<24?0:v*gains[i]')
    s=s.replace('total=169','total=193').replace('max="169"','max="193"').replace('2:49','3:13')
    s=s.replace('total=Math.min(...tracks','total=24+Math.min(...tracks').replace('t.src.start(start,offset)','t.src.start(start+Math.max(0,24-offset),Math.max(0,offset-24))')
    s=s.replace('<button data-t="0">Count-in</button>','<button data-t="0">Power</button><button data-t="12">Login</button><button data-t="18">Shell</button><button data-t="24">Music</button>')
    s=s.replace('data-t="39.5"','data-t="63.5"').replace('data-t="109.4"','data-t="133.4"').replace('data-t="133"','data-t="157"')
    s=re.sub(r'<option value="([0-9.]+)"',lambda m:f'<option value="{float(m[1])+24:.3f}"',s)
    s=s.replace('Native ICON2 stage','8 × 4 control room').replace('Click any of the 16 ICON2 screens to enlarge it.', 'The first 24 seconds show the condensed boot with credentials masked. Choose Music to skip ahead. Click a console to enlarge it.')
    s=s.replace('Press Play to load the ten local recordings.', 'Press Play for startup or select Music and press Play.')
    return s
wall.console(customize,'Pipe-Grid.html')
