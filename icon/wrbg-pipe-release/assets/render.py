#!/usr/bin/env python3
"""Render a fictional, audio-reactive SCADA pixel stage for the selected song."""
import argparse
import array
import hashlib
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W, H, FPS = 640, 360, 24
DURATION = 165.2
TRACK = '49994749-b70b-4972-8c36-e62ab2c917e1'
CHAPTERS = [
    (0, 6.44, 'BOOT / INSTRUMENTAL', 'TELEMETRY BOOT', 'Instrumental opening; no sung phrase shown.'),
    (6.44, 17.52, 'INTRO / PLANT', 'PRESSURE STEADY', 'The sung telemetry intro opens onto the fictional river plant.'),
    (17.52, 21.42, 'GAUGES', 'A THOUSAND READINGS', 'First verse: gauges and queue arrive.'),
    (21.42, 24.62, 'THERMOS / BLUE', 'THE OPERATOR LIFTS HIS THERMOS', 'Operator and unusual blue readings.'),
    (24.62, 31.02, 'REPORTS', 'FLOW REPORTS IN TRIPLICATE', 'Reports fill the buffer and the console hesitates.'),
    (31.02, 33.84, 'CAPACITY QUESTION', 'HOW MUCH ROOM REMAINS?', 'First pre-chorus question.'),
    (33.84, 38.56, 'SELF CHECK', 'WHO CHECKED THE METER?', 'The meter answers its own audit.'),
    (38.56, 43.34, 'FIRST OVERFLOW', 'BUFFER OVERFLOW', 'First chorus: green display contradicts the overflowing queue.'),
    (43.34, 51.30, 'FORTY MORE', 'FORTY MORE', 'Returned alarms and the first pipe question.'),
    (51.30, 54.58, 'NIGHT SHIFT', 'WARNINGS: KNOWN', 'Second verse starts at the alarm list.'),
    (54.58, 61.30, 'CABINET TONE', 'TAP TAP / BEEP', 'Field tech, cabinet and river.'),
    (61.30, 65.70, 'COUNTER', '999 + 1 = SPACE', 'Counter rolls past its frame.'),
    (65.70, 72.42, 'CHART RESPONSE', 'IS THE SYSTEM STABLE?', 'Second pre-chorus leads to the chart response.'),
    (72.42, 85.92, 'SECOND OVERFLOW', 'BUFFER OVERFLOW', 'Second chorus and repeated pipe question.'),
    (85.92, 91.88, 'GLITCH BREAK', 'ONE MORE READING', 'Digits peel from the panel.'),
    (91.88, 98.82, 'LATE SHIFT', 'HAND BESIDE THE PANEL', 'Human beside panel, then ask the late shift.'),
    (98.82, 108.62, 'VISIBLE LIMIT', 'WRITE THE LIMIT', 'Visible limit, off-line copy and human interpretation.'),
    (108.62, 115.24, 'CAPACITY ALARM', 'CONSULT THE OPERATOR', 'Spoken capacity alarm and instrumental gap.'),
    (115.24, 131.98, 'BACKUP / KEY', 'BACKUP AND READBACK', 'Spare key, recovery and plain-print note.'),
    (131.98, 147.88, 'FINAL CHORUS', 'BUFFER OVERFLOW', 'Final chorus moves from overflow to person and gauge.'),
    (147.88, 151.72, 'NEXT SHIFT', 'IS IT FIXED?', 'Outro questions and shift handoff.'),
    (151.72, 154.50, 'NEW READING', 'NEW READING', 'Last sung/spoken packet arrives.'),
    (154.50, 165.2, 'INSTRUMENTAL TAIL', 'MONITORING', 'Instrumental tail; no lyric phrase held after the voice.'),
]
# Reuse each drawn story state where the sung phrase divides a longer action.
VISUAL_INDEX = [0,1,1,2,2,3,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,18]
assert len(CHAPTERS)==len(VISUAL_INDEX)
BG = (7, 13, 25)
PANEL = (14, 30, 45)
EDGE = (41, 89, 103)
CYAN = (61, 225, 224)
GREEN = (123, 246, 131)
AMBER = (255, 205, 91)
RED = (255, 99, 114)
MAGENTA = (242, 98, 222)
WHITE = (229, 245, 240)
BLUE = (78, 128, 245)

def font(size=16, bold=False):
    paths = ['/System/Library/Fonts/Menlo.ttc', '/System/Library/Fonts/Supplemental/Courier New Bold.ttf',
             '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf']
    for p in paths:
        try: return ImageFont.truetype(p, size, index=1 if bold and p.endswith('.ttc') else 0)
        except Exception: pass
    return ImageFont.load_default()
F10, F12, F16, F20, F29 = [font(n, True) for n in (10, 12, 16, 20, 29)]

def center(draw, text, y, color=WHITE, f=F20):
    b = draw.textbbox((0,0), text, font=f)
    draw.text(((W-(b[2]-b[0]))//2,y), text, fill=color, font=f)

def panel(d, box, fill=PANEL, outline=EDGE, width=2):
    d.rectangle(box, fill=fill, outline=outline, width=width)
    x0,y0,x1,y1=box
    d.rectangle((x0+3,y0+3,x0+9,y0+9), fill=CYAN)
    d.rectangle((x1-9,y1-9,x1-3,y1-3), fill=outline)

def human(d, x, y, c=AMBER, arm=False):
    # Original eight-bit night-shift sprite, no real person or site depiction.
    d.rectangle((x+8,y,x+24,y+12), fill=c)
    d.rectangle((x+5,y+4,x+27,y+8), fill=c)
    d.rectangle((x+10,y+13,x+22,y+24), fill=(237,187,137))
    d.rectangle((x+7,y+25,x+25,y+49), fill=BLUE)
    d.rectangle((x+10,y+28,x+13,y+46), fill=CYAN)
    d.rectangle((x+19,y+28,x+22,y+46), fill=CYAN)
    d.rectangle((x+7,y+49,x+13,y+63), fill=(79,102,142))
    d.rectangle((x+19,y+49,x+25,y+63), fill=(79,102,142))
    d.rectangle((x+1,y+30,x+6,y+43), fill=(237,187,137))
    d.rectangle((x+26,y+26,x+32,y+(35 if arm else 45)), fill=(237,187,137))

def rms_values():
    proc = subprocess.run(['ffmpeg','-v','error','-i',str(HERE/'song.mp3'),'-ac','1','-ar','8000','-f','s16le','-'],capture_output=True,check=True)
    pcm=array.array('h'); pcm.frombytes(proc.stdout)
    values=[]
    for i in range(math.ceil(DURATION*FPS)):
        a=int(i*8000/FPS); b=min(len(pcm),int((i+1)*8000/FPS))
        window=pcm[a:b]
        values.append(min(1.0,(sum(abs(v) for v in window)/max(1,len(window)))/6900))
    return values

def stage_at(t):
    return next((i for i,c in enumerate(CHAPTERS) if c[0]<=t<c[1]), len(CHAPTERS)-1)

def headline_at(stage,t):
    h=CHAPTERS[stage][3]
    changes={
        1:[(11.62,'RIVER PLANT')],
        3:[(23.96,'UNUSUALLY BLUE')],
        6:[(35.70,'THE METER CHECKED ITSELF')],
        8:[(47.64,'THE PIPE SAYS WHO?')],
        10:[(57.72,'RIVER MEASURED PACE')],
        12:[(71.36,'PLEASE RESTART')],
        13:[(81.90,'THE PIPE SAYS WHO?')],
        14:[(88.78,'NUMBERS PEEL')],
        15:[(97.28,'ASK THE PERSON')],
        16:[(102.08,'A THOUSAND FACTS'),(105.08,'WHAT THEY MEAN')],
        17:[(112.60,'ALARM ACKNOWLEDGED')],
        18:[(118.88,'CLEAR QUEUE / CONFIRM'),(122.08,'RIVER KEEPS GOING'),(125.38,'CHECK THE LIMIT')],
        19:[(141.02,'THE PIPE SAYS WHO?'),(143.46,'READ THE PAGE'),(146.20,'CHECK PERSON + GAUGE')],
        20:[(149.96,'IS IT DONE?')],
        21:[(153.94,'RECEIVED')],
    }
    for at,text in changes.get(stage,[]):
        if t>=at:h=text
    return h

def plant_scene(d, idx, stage, t, amp, headline):
    """Wide pixel stage used between dashboard shots for visual breathing room."""
    panel(d,(14,43,626,305),fill=(7,22,37))
    d.rectangle((17,46,623,145),fill=(8,20,43))
    for k in range(22):
        x=24+(k*79)%580; y=55+(k*37)%84
        d.rectangle((x,y,x+2,y+2),fill=CYAN if k%3 else MAGENTA)
    d.polygon([(17,175),(96,128),(179,171),(269,119),(358,177),(465,135),(623,181)],fill=(20,43,64))
    d.rectangle((17,243,623,301),fill=(11,45,62))
    for x in range(18,623,20):
        yy=251+int(4*math.sin((x+t*22)/20))
        d.line((x,yy,x+15,yy),fill=(31,128+int(45*amp),151),width=3)
    # Two round clarifier tanks and a deliberately fictional control house.
    for x in (165,278):
        d.ellipse((x-37,164,x+37,206),fill=(29,62,76),outline=CYAN,width=3)
        d.rectangle((x-37,185,x+37,235),fill=(30,69,80),outline=EDGE,width=3)
        d.rectangle((x-45,231,x+45,238),fill=(49,92,99))
        d.ellipse((x-23,178,x+23,195),outline=GREEN,width=2)
    d.rectangle((398,151,555,239),fill=(29,46,63),outline=CYAN,width=3)
    d.rectangle((414,169,470,217),fill=(10,64,52),outline=GREEN,width=2)
    d.rectangle((485,169,539,217),fill=(20,52,73),outline=BLUE,width=2)
    d.rectangle((390,146,563,155),fill=(76,96,109))
    # Animated data packets travel from tanks to the cabinet.
    d.line((203,216,398,216),fill=CYAN,width=8)
    for p in range(5):
        x=208+int((p*40+t*(28+25*amp))%180)
        d.rectangle((x,211,x+8,220),fill=MAGENTA if idx in (7,16) else AMBER)
    if idx in (1,12,15,16): human(d,78,192,arm=idx!=1)
    if idx==7:
        d.text((376,252),'RIVER' if t>=57.72 else 'TAP',font=F20,fill=AMBER)
        d.text((482,252),'FLOW' if t>=57.72 else 'BEEP',font=F20,fill=CYAN)
        for k in range(4):
            x=530+k*13
            d.rectangle((x,190-amp*(k+1)*8,x+7,203),fill=MAGENTA)
    if idx==12:
        d.text((196,251),'ASK THE NIGHT SHIFT' if t>=97.28 else 'VOICE BESIDE THE GATE',font=F16,fill=AMBER)
        d.rectangle((490,177,530,204),fill=(66,39,40),outline=RED,width=2)
        d.text((496,185),'?',font=F16,fill=WHITE)
    if idx==15:
        d.rectangle((331,248,447,287),fill=(90,74,44),outline=AMBER,width=2)
        d.text((342,255),'OFF-LINE',font=F12,fill=WHITE)
        d.ellipse((470,254,489,273),outline=AMBER,width=3)
        d.line((486,266,516,281),fill=AMBER,width=3)
    if idx==16:
        for k in range(8):
            x=50+k*74+int(math.sin(t*5+k)*8)
            y=285-int(amp*13)-int((1+math.sin(t*8+k))*6)
            d.rectangle((x,y,x+8,y+8),fill=[CYAN,MAGENTA,AMBER,GREEN][k%4])
        if t>=146.20: d.text((214,250),'PERSON + GAUGE',font=F16,fill=GREEN)
    d.rectangle((28,60,612,104),fill=(7,25,39),outline=EDGE,width=2)
    center(d,headline,69,AMBER if idx in (7,16) else CYAN,F20)

def draw_frame(t, amp):
    stage=stage_at(t); idx=VISUAL_INDEX[stage]
    start,end,label,_,_=CHAPTERS[stage]
    headline=headline_at(stage,t)
    f=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(f)
    beat=math.sin(t*math.tau*2.8)
    pulse=max(0,beat)*amp
    # Plant-room grid and distant cyan river: an invented stage, not actual telemetry.
    for x in range(0,W,32): d.line((x,30,x,H-27),fill=(15,32,49))
    for y in range(30,H-27,24): d.line((0,y,W,y),fill=(15,32,49))
    for x in range(0,W,14):
        yy=316+int(4*math.sin((x+t*18)/21))
        d.line((x,yy,x+11,yy),fill=(18,94+int(35*amp),117),width=2)
    d.rectangle((0,0,W,29),fill=(6,27,39))
    d.text((15,7),'WRBG  /  THE PIPE SAYS WHO',font=F12,fill=CYAN)
    d.text((470,7),'FICTIONAL SCADA',font=F10,fill=AMBER)
    d.line((0,29,W,29),fill=CYAN,width=2)
    d.rectangle((0,H-26,W,H),fill=(8,29,42))
    d.line((0,H-26,W,H-26),fill=EDGE,width=2)
    d.text((15,H-20),f'{stage+1:02d} / {len(CHAPTERS):02d}  {label}',font=F12,fill=WHITE)
    d.text((535,H-20),f'{int(t//60):02d}:{int(t%60):02d}',font=F12,fill=CYAN)
    # Progress, clean and bounded audio response.
    d.rectangle((0,H-2,int(W*t/DURATION),H),fill=CYAN)
    for k in range(13):
        hh=2+int(amp*(4+(k*7)%14))
        d.rectangle((388+k*10,H-8-hh,393+k*10,H-9),fill=CYAN if k<9 else AMBER)
    if idx in (1,7,12,15,16):
        plant_scene(d,idx,stage,t,amp,headline)
        return f
    panel(d,(14,43,406,305)); panel(d,(418,43,626,305))
    d.text((30,53),headline,font=F16,fill=AMBER if idx in (4,5,8,9,10,11,14) else CYAN)
    # Shared isometric pipe with moving packets and changing colour on overflow.
    pipe_color=RED if idx in (4,5,10,11,14) else CYAN
    d.rectangle((39,180,364,207),fill=(17,57,69),outline=EDGE,width=2)
    d.rectangle((43,187,360,200),fill=(13,30,45))
    for p in range(8):
        px=43+int((p*51+t*(54+40*amp))%310)
        d.rectangle((px,190,px+9,197),fill=pipe_color if p%3 else BLUE)
    d.polygon([(364,180),(388,193),(364,207)],fill=pipe_color)
    d.text((35,217),'RIVER FLOW  > > >',font=F12,fill=CYAN)
    # Twin readouts, one remains green far too long.
    d.text((434,58),'SYSTEM STATUS',font=F12,fill=CYAN)
    status='GREEN' if idx<12 else ('REVIEW' if idx<16 else 'CHECKED')
    d.rectangle((432,79,612,125),fill=(9,53,35) if status=='GREEN' else (62,45,27),outline=GREEN if status=='GREEN' else AMBER,width=2)
    d.text((448,85),status,font=F29,fill=GREEN if status=='GREEN' else AMBER)
    d.text((434,139),'QUEUE DEPTH',font=F12,fill=WHITE)
    depth= min(999,int(30+t*7+(beat+1)*amp*24)) if stage<20 else max(1,int(130-(t-147.88)*18))
    if idx in (4,5,10,11,14):depth=999
    d.text((434,154),f'{depth:03d} / 128',font=F20,fill=RED if depth>128 else GREEN)
    d.rectangle((434,185,608,196),outline=EDGE,width=1)
    d.rectangle((436,187,436+min(170,int(depth/128*170)),194),fill=RED if depth>128 else GREEN)
    d.text((434,223),'ALARM COUNT',font=F12,fill=WHITE)
    alarms=40 if idx in (4,5,10,11,14) else (0 if idx>=16 else idx//3)
    d.text((434,240),f'{alarms:02d}',font=F29,fill=RED if alarms else GREEN)
    # Chapter-specific legible story layers.
    if idx==0:
        d.rectangle((52,95,358,156),outline=GREEN,width=2)
        d.text((67,105),'BOOT: TELEMETRY ONLINE',font=F16,fill=GREEN)
        d.text((67,130),'PACKETS IN: 0001',font=F12,fill=CYAN)
    elif idx in (1,2):
        human(d,66,91,arm=idx==2)
        d.rectangle((105,126,121,146),fill=(137,80,48),outline=AMBER)
        d.text((149,105),'THERMOS / NIGHT SHIFT',font=F12,fill=WHITE)
        if idx==2 and stage>=4:
            for i in range(3):
                d.rectangle((198+i*15,114-i*6,292+i*15,152-i*6),fill=(39,62,85),outline=BLUE)
            d.text((187,154),'x3 REPORTS',font=F12,fill=BLUE)
    elif idx==3:
        d.ellipse((130,88,252,163),outline=AMBER,width=5)
        d.arc((145,94,238,160),20,320,fill=GREEN,width=5)
        d.text((141,114),'SELF' if t>=35.70 else 'ROOM',font=F20,fill=GREEN)
        d.text((35,265),'CHECKER -> CHECKER -> CHECKER' if t>=35.70 else ('METER SAYS ENOUGH' if t>=32.84 else 'CAPACITY?'),font=F12,fill=AMBER)
    elif idx in (4,5,10):
        for i in range(5):
            x=50+i*67; h=18+(i*19+int(t*16))%70
            d.rectangle((x,166-h,x+24,166),fill=RED if i%2 else MAGENTA)
        d.text((47,244),'ACK  /  LOG  /  RETURN  +40',font=F12,fill=RED)
    elif idx in (6,7):
        d.rectangle((52,88,359,163),fill=(9,35,44),outline=AMBER,width=2)
        for i,s in enumerate(('ALARM 01: KNOWN','ALARM 02: KNOWN','ALARM 03: KNOWN')):
            d.text((68,97+i*19),s,font=F12,fill=GREEN)
        if idx==7:
            d.text((38,248),'TAP  TAP',font=F20,fill=AMBER)
            d.text((232,248),'BEEP',font=F20,fill=CYAN)
    elif idx==8:
        d.text((82,98),'999',font=F29,fill=GREEN)
        d.text((202,98),'+  1  =',font=F20,fill=AMBER)
        d.text((92,245),'NO FIELD LEFT',font=F16,fill=RED)
    elif idx==9:
        d.rectangle((45,92,371,159),fill=(65,27,40),outline=RED,width=3)
        d.text((69,112),'PLEASE RESTART' if t>=71.36 else 'ACCORDING TO CHART',font=F20,fill=WHITE)
    elif idx==11:
        for i in range(24):
            x=34+(i*53+int(t*37))%340; y=85+(i*31+int(t*9))%79
            d.text((x,y),str((i+int(t*8))%10),font=F16,fill=[RED,CYAN,MAGENTA][i%3])
    elif idx in (12,13,14):
        human(d,78,92,arm=True)
        d.rectangle((177,103,353,156),fill=(37,47,51),outline=AMBER,width=2)
        d.text((190,112),'HUMAN READBACK',font=F12,fill=WHITE)
        d.text((190,135),'LIMIT: 128',font=F12,fill=AMBER)
        if idx==14:
            d.rectangle((33,247,389,281),fill=(75,29,43),outline=RED,width=2)
            d.text((45,254),'CONSULT THE OPERATOR',font=F16,fill=WHITE)
    elif idx==15:
        human(d,75,93,arm=True)
        d.rectangle((171,95,280,145),fill=(82,66,39),outline=AMBER,width=2)
        d.text((181,103),'BACKUP',font=F12,fill=WHITE)
        d.text((181,123),'OFF-LINE',font=F12,fill=WHITE)
        d.ellipse((302,102,320,120),outline=AMBER,width=4)
        d.line((319,112,338,125),fill=AMBER,width=4)
        d.text((52,249),'CONFIRM THE READINGS',font=F16,fill=GREEN)
    elif idx in (16,17):
        human(d,79,98,arm=True)
        d.text((170,109),'PERSON  +  GAUGE',font=F16,fill=GREEN)
        if t>=150.94: d.text((39,250),'HAND OFF TO NEXT SHIFT',font=F12,fill=AMBER)
    else:
        d.rectangle((89,99,310,158),fill=(25,54,62),outline=CYAN,width=2)
        d.text((110,114),'PACKET 0001',font=F16,fill=CYAN)
        if stage==22: d.text((82,250),'SIGNAL CONTINUES',font=F12,fill=WHITE)
    # Active pulse marker. Hard ending keeps the last stage and then cuts with audio.
    rr=4+int(pulse*6)
    d.ellipse((385-rr,68-rr,385+rr,68+rr),fill=RED if idx in (4,5,10,11,14) else GREEN)
    return f

def write_storyboard(amps):
    art=HERE/'art'; art.mkdir(exist_ok=True)
    rows=[]; cards=[]
    for i,(start,end,label,headline,action) in enumerate(CHAPTERS):
        tm=start+min(2,(end-start)/2)
        f=draw_frame(tm,amps[min(len(amps)-1,int(tm*FPS))])
        name=f'{i+1:02d}.png'; f.save(art/name)
        rows.append({'index':i+1,'start':start,'end':end,'scene':label,'headline':headline,'action':action,'image':f'art/{name}','timingBasis':'faster-whisper small.en phrase onset, reconciled to catalogue lyric order; not a listening review'})
        cards.append((name,f.resize((480,270),Image.Resampling.NEAREST),start,end,label))
    (HERE/'timeline.json').write_text(json.dumps({'trackId':TRACK,'durationSeconds':DURATION,'fps':FPS,'renderSize':[1920,1080],
        'artSize':[W,H],'sourceAudio':'song.mp3','sectionTiming':'ASR phrase onsets reconciled with catalogue lyric order; asr-raw.json is fallible; audio reactive throughout',
        'chapters':rows},indent=2)+'\n')
    sheet=Image.new('RGB',(960,math.ceil(len(cards)/2)*305),(6,13,24)); d=ImageDraw.Draw(sheet)
    for k,(name,img,a,b,label) in enumerate(cards):
        x=(k%2)*480; y=(k//2)*305
        sheet.paste(img,(x,y+24)); d.text((x+8,y+4),f'{a:05.1f}-{b:05.1f}  {label}',font=F12,fill=WHITE)
    sheet.save(HERE/'contact-sheet.png')
    cards_html='\n'.join(f'<figure><img src="art/{r["index"]:02d}.png" alt="{r["action"]}"><figcaption>{r["start"]:.1f}–{r["end"]:.1f}s · {r["scene"]}: {r["action"]}</figcaption></figure>' for r in rows)
    (HERE/'treatment.html').write_text('<!doctype html><meta charset="utf-8"><title>The Pipe Says Who — illustrated treatment r02</title><style>body{margin:0;background:#07101d;color:#e5f5f0;font:16px system-ui}header{padding:3rem;max-width:900px;margin:auto}h1{color:#3de1e0}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(400px,1fr));gap:16px;padding:20px}figure{margin:0;background:#112337;padding:10px}img{width:100%;image-rendering:pixelated}figcaption{padding:12px;line-height:1.5}</style><header><h1>The Pipe Says Who — r02</h1><p>SCADA chiptune scene treatment · '+str(len(CHAPTERS))+' timed procedural pixel scenes · fictional plant and controls. Phrase cues now follow local ASR onset evidence reconciled to source lyric order; this is not a completed listening review. No real telemetry.</p><p><a href="the-pipe-says-who-scada-chiptune-1080p-r02.mp4">Play the master</a> · <a href="timeline.json">View editable timeline</a></p></header><main>'+cards_html+'</main>')

def render(amps, seconds=None):
    frames=math.ceil((seconds or DURATION)*FPS)
    dest=HERE/('preview-8s.mp4' if seconds else 'the-pipe-says-who-scada-chiptune-1080p-r02.mp4')
    temp=dest.with_suffix('.building.mp4')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
         '-r',str(FPS),'-i','pipe:0','-i',str(HERE/'song.mp3'),'-filter:v','scale=1920:1080:flags=neighbor,format=yuv420p',
         '-c:v','libx264','-preset','veryfast','-crf','17','-profile:v','high','-c:a','aac','-b:a','256k',
         '-frames:v',str(frames),'-t',str(seconds or DURATION),'-movflags','+faststart','-shortest',str(temp)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(frames):
            p.stdin.write(draw_frame(i/FPS,amps[i]).tobytes())
            if i and i%480==0: print(f'{i/FPS:.0f}s / {seconds or DURATION:.0f}s',flush=True)
    except BrokenPipeError:
        pass
    finally:
        p.stdin.close()
    if p.wait()!=0: raise RuntimeError('FFmpeg render failed; staged output retained')
    temp.replace(dest)
    print(dest)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--storyboard',action='store_true');a.add_argument('--preview',action='store_true');a.add_argument('--render',action='store_true');x=a.parse_args()
    amps=rms_values()
    if x.storyboard: write_storyboard(amps)
    if x.preview: render(amps,8)
    if x.render: render(amps)
