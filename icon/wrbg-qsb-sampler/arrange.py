"""Phrase paths through Suno MIDI attacks, scored against their own stems."""
from pathlib import Path
import json, subprocess
import mido
import numpy as np
T=4329

def candidates(name,lo,hi,recover=False):
    base=Path('assets')/name
    pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',base.with_suffix('.mp3'),'-ac','1','-ar','8000','-f','f32le','-']),'<f4')
    frames=np.lib.stride_tricks.sliding_window_view(np.pad(pcm,(376+120,2400)),960)[::400][:T]
    spec=abs(np.fft.rfft(frames*np.hanning(960),2048))
    short=abs(np.fft.rfft(frames[:,:640]*np.hanning(640),2048))
    norm=np.maximum(.1,short[:,64:800].max(axis=1))
    time=.327
    live={}
    recent=[]
    for m in mido.MidiFile(base.with_suffix('.mid')):
        time+=m.time
        if m.type not in ('note_on','note_off') or not lo<=m.note<=hi:continue
        p=m.note
        if p in live:
            a,v=live.pop(p)
            b=min(T,max(a+2,round(time*20)))
            if a+2<=T:
                k=440*2**((p-69)/12)*2048/8000
                power=spec[a:min(b,a+3)]
                fundamental=power[:,round(k)].mean()
                peak=fundamental+.32*power[:,round(2*k)].mean()
                if name=='Synth':
                    # Require local support, retaining quiet attacks in a repeated figure.
                    z=min(b,a+3)
                    rel=short[:,round(k)]/norm
                    if recover:
                        # Look for a coherent harmonic series when the fundamental is masked.
                        r1,r2,r3=[(short[a:z,round(k*j)]/norm[a:z]).mean() for j in (1,2,3)]
                        if peak>.7 and r1+.55*r2+.42*r3>=.19:
                            yield a,b,p,v,float(peak+.4*power[:,round(k*3)].mean())
                        continue
                    if rel[a:z].mean()<.23 and not (a and rel[max(0,a-8):a].max()>.22 and any(q==p and a-9<=i<a for i,q in recent)):continue
                    recent.append((a,p))
                    peak=fundamental+.32*power[:,round(2*k)].mean()
                if peak>.7:yield a,b,p,v,float(peak)
        if m.type=='note_on' and m.velocity:live[p]=round(time*20),m.velocity

def path(groups,role):
    # Dynamic programming over whole phrases, avoiding octave flips at chord changes.
    prev={None:(0,[])}
    for group in groups:
        now={}
        for e in group:
            a,b,p,v,s=e
            weight=(1.35 if role=="Synth" else .6)*np.log1p(s)+v/95+.08*min(5,b-a)
            weight+=dict(Synth=.065*(p-60),Keyboard=0,Bass=-.075*(p-30))[role]
            def cost(q):
                if q is None:return 0
                leap=abs(q-p)
                return .085*leap+.16*max(0,leap-7)
            best=max(((value+weight-cost(q),line+[e]) for q,(value,line) in prev.items()),key=lambda x:x[0])
            if p not in now or best[0]>now[p][0]:now[p]=best
        prev=now
    return max(prev.values(),key=lambda x:x[0])[1]

def arrange(role,lo,hi,spacing):
    events=sorted(candidates(role,lo,hi))
    groups=[]
    for e in events:
        if role=='Bass' and e[3]<50:continue
        if role=='Keyboard' and (lead[e[0]] or e[3]<55):continue
        if not groups or e[0]-groups[-1][0][0]>=spacing:groups.append([])
        if not groups[-1] or groups[-1][0][0]==e[0]:groups[-1].append(e)
    phrases=[]
    for g in groups:
        if not phrases or g[0][0]-phrases[-1][-1][0][0]>=10:phrases.append([])
        phrases[-1].append(g)
    notes=[e for phrase in phrases for e in path(phrase,role)]
    data=np.zeros(T,'u1')
    log=[]
    for i,(a,b,p,v,s) in enumerate(notes):
        end=notes[i+1][0] if i+1<len(notes) else T
        if role=='Synth':
            if end-b<=1:b=end
        else:b=min(b,a+(6 if role=='Bass' else 5))
        b=min(end,b)
        if role=='Keyboard':
            busy=np.flatnonzero(lead[a:b])
            if len(busy):b=a+busy[0]
            if b-a<2:continue
        # Alternate the tag on contiguous identical notes to retrigger the envelope.
        data[a:b]=p|(128 if a and data[a-1]==p else 0)
        log.append([a,int(b),p])
    assert len(log)==np.sum((data!=0)&(data!=np.r_[0,data[:-1]]))
    assert all(np.all((data[a:b]&127)==p) for a,b,p in log)
    print(role,len(phrases),len(log),np.count_nonzero(data),'adjacent repeats',sum(x[1]==y[0] and x[2]==y[2] for x,y in zip(log,log[1:])))
    report[role]=log
    return data

def recover_phrases(lead):
    # Preserve every existing attack and duration. Only consider long rests.
    new=np.zeros_like(lead)
    events=sorted(candidates('Synth',60,88,True))
    edges=np.r_[0,np.flatnonzero(np.diff(lead==0))+1,T]
    added=[]
    for left,right in zip(edges,edges[1:]):
        if lead[left] or right-left<8:continue
        groups=[]
        for e in events:
            if not left<=e[0]<=right-2:continue
            if not groups or e[0]-groups[-1][0][0]>=2:groups.append([e])
            elif groups[-1][0][0]==e[0]:groups[-1].append(e)
        runs=[]
        for g in groups:
            if not runs or g[0][0]-runs[-1][-1][0][0]>9:runs.append([])
            runs[-1].append(g)
        for run in runs:
            if len(run)<2:continue
            notes=path(run,'Synth')
            for i,(a,b,p,v,power) in enumerate(notes):
                end=notes[i+1][0] if i+1<len(notes) else right
                b=min(end,b)
                if end-b==1:b=end
                added.append([a,int(b),p])
    # Re-tag contiguous duplicates on both sides of an insertion.
    combined=sorted(report['Synth']+added)
    for a,b,p in combined:
        assert not new[a:b].any()
        new[a:b]=p|(128 if a and new[a-1]==p else 0)
    assert np.sum((new!=0)&(new!=np.r_[0,new[:-1]]))==len(combined)
    report['Synth']=combined
    print('Recovered',len(added),'attacks,',int(np.sum((lead==0)&(new!=0))),'ticks')
    Path('build/recovered.json').write_text(json.dumps(added))
    return new

report={}
lead=recover_phrases(arrange('Synth',60,88,2))
keys=arrange('Keyboard',48,59,3)
bass=arrange('Bass',22,47,4)
assert not np.any((lead>0)&(keys>0))
for file,data in [('score',lead),('bass',bass),('harmony',keys)]:data.tofile('build/'+file)
Path('build/parts.json').write_text(json.dumps(report))
print([n for n in report['Synth'] if 800<=n[0]<840])
