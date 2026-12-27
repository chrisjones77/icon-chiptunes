"""The wall is a single capture. Browser controls only mix or zoom the recording."""
from take import *
def customize(s):
    names=[None]*32
    names[3]=1
    for i,k in enumerate(slots):names[k]=ids[i]
    if not lab:
        for i in range(5):
            names[scope[i]]='RX '+str(32+i)
            names[info[i]]=['Title','Coordinator','Transport','Clarifier link','UV peaks'][i]
    rects=[[i%8*320,i//8*240,320,240,n] for i,n in enumerate(names)]
    ui=(root/'plant/ui.js').read_text().split('units.forEach')[0]
    ui=ui[:ui.index('const rects=')]+'const rects='+json.dumps(rects)+';\n'+ui[ui.index('let chosen='):]
    ui=ui.replace('s=1080/h','s=960/h').replace("16 DISPLAYS","8 × 4 GRID")
    for a,b in [('1920-x-w','2560-x-w'),('1080-y-h','960-y-h'),('/19.2','/25.6'),('/10.8','/9.6'),('960-(x+w/2)','1280-(x+w/2)')]:ui=ui.replace(a,b)
    ui=ui.replace("'Enlarge node '+rects[i][4]","'Enlarge '+(typeof rects[i][4]==='number'?'node ':'')+rects[i][4]").replace("'NODE '+id","(typeof id==='number'?'NODE ':'')+id")
    s=s[:s.index('const panels=')]+ui+s[s.index('async function load()'):]
    css=(root/'plant/ui.css').read_text().split('#train')[0]
    s=s.replace('</style>',css+'''#wall,#wall video{aspect-ratio:8/3}
    #wall:fullscreen{width:min(100vw,266.66667vh);height:min(100vh,37.5vw)}
    main{display:block}aside{margin-top:24px}#strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,325px),1fr));gap:6px}
    #wall video{object-fit:fill}
    </style>''')
    s=s.replace('total=169','total=193').replace('max="169"','max="193"').replace('2:49','3:13')
    s=s.replace('total=Math.min(...tracks','total=24+Math.min(...tracks').replace('t.src.start(start,offset)','t.src.start(start+Math.max(0,24-offset),Math.max(0,offset-24))')
    s=s.replace('<button data-t="0">Count-in</button>','<button data-t="0">Power</button><button data-t="12">Login</button><button data-t="18">Shell</button><button data-t="24">Music</button>')
    s=s.replace('data-t="39.5"','data-t="63.5"').replace('data-t="109.4"','data-t="133.4"').replace('data-t="133"','data-t="157"')
    s=re.sub(r'<option value="([0-9.]+)"',lambda m:f'<option value="{float(m[1])+24:.3f}"',s)
    s=s.replace('Native ICON2 stage','ARCNET treatment train').replace('16 ICON2','21 ICON2').replace('µs START SPREAD','µs PERFORMER START SPREAD').replace('VIDEO &nbsp; 3 × 2','QNX &nbsp; 8 × 4')
    buttons=''.join(f'<button data-roles="{i*2},{i*2+1}">{name}</button>' for i,name in enumerate(['Intake','Aeration','Pumping','Clarifier','UV']))
    s=s.replace('<nav class="rule">','<nav id="units"><small>SOLO PAIR</small>'+buttons+'</nav><nav class="rule">')
    s=s.replace('Six ICON2s draw the plant live in QNX from the score. Click a display to enlarge it, then click again to return.', '21 ICON2s and one LEXICON. Click a screen to enlarge it. Nodes 32–36 draw the five units, their input histories and auxiliary pages. The screens follow the original ARCNET performance. Playback controls change the audio only.')
    if lab:
        s=s.replace('21 ICON2','31 ICON2').replace('Nodes 32–36 draw the five units, their input histories and auxiliary pages.', 'Every cell is one machine. Nodes 32–36 run the plant, 37–41 plot inputs and 42–46 report to the LEXICON. ARCNET TOP shows source readings per second for each reporting node and the cumulative total.')
        s=s.replace('<button id="wide">','<button id="top">ARCNET Top</button><button id="wide">').replace('focusNode(-1);\n',"""focusNode(-1);
document.getElementById('top').onclick=()=>focusNode(3);
""",1)
    if '--groove' in sys.argv:
        s=s.replace('<button id="top">','<button id="stage">Band stage</button><button id="top">')
        s=s.replace('function focusNode(n){','function focusNode(n,stage=false){')
        s=s.replace('=rects[n],s=960/h;', "=(stage?[640,240,960,480,'BAND STAGE']:rects[n]),s=960/h;")
        s=s.replace("document.getElementById('top').onclick", "document.getElementById('stage').onclick=()=>focusNode(10,true);\ndocument.getElementById('top').onclick")
        s=s.replace('Every cell is one machine.', 'Band stage enlarges all six centre screens. Try Voices to hear the lead and the shared harmony part, or solo them separately below. Every cell is one machine.')
        s=s.replace('>Voices</button>', '>Voices</button><button data-roles="0">Lead</button><button data-roles="1">Trio</button>')
    return s.replace('Press Play to load the ten local recordings.', 'Press Play for the condensed boot or select Music and press Play.')
if lab and '--review' in sys.argv:
    wall.cap=cap/'review'
    for name in ['mix.json']+[f'{i}.flac' for i in range(10)]:
        if not (wall.cap/name).exists():(wall.cap/name).hardlink_to(cap/name)
if '--five' in sys.argv:
    assert '--groove' in sys.argv and '--lab' in sys.argv
    wall.cap=root/('build/synth' if '--synth' in sys.argv else 'build/five')
    def title(s):
        s=customize(s)
        s=s.replace('24+Math.min(...tracks','Math.min(...tracks').replace('t.src.start(start+Math.max(0,24-offset),Math.max(0,offset-24))','t.src.start(start,offset)')
        s=s.replace('ARCNET treatment train','5-Bit ICON Video Wall').replace('WASI RIVER BLUEGRASS</strong>','WASI RIVER BLUEGRASS / 5-BIT ICON VIDEO WALL</strong>')
        s=s.replace('<button data-t="12">Login</button><button data-t="18">Shell</button>', '<button data-t="5">Login</button><button data-t="10">Shell</button><button data-t="12">5-Bit title</button>')
        s=s.replace('Press Play for the condensed boot or select Music and press Play.', 'Choose 5-Bit title for the native marquee and instrumental reprise, or Music for the complete song. Press Play.')
        s=s.replace('Native QNX sync · No timing edits','Native QNX · Title reprise at 0:12 · Full take at 0:24')
        if '--synth' in sys.argv:
            s=s.replace('8 MIDI instruments · 2 sampled voices','10 MIDI parts · native oscillators')
            s=s.replace('<h1>The Pipe Says Who?</h1>', '<h1>The Pipe Says Who? · Synth edition</h1>')
            s=s.replace('Band stage enlarges','Ten ICON2s synthesize every note from MIDI. The singers play wordless melodies. Band stage enlarges')
        return s
    wall.console(title,'Five-Bit.html')
else:wall.console(customize,'Pipe-Lab.html' if lab else 'Pipe-Train.html')
