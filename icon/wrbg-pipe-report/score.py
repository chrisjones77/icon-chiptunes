from pathlib import Path
import json,re
root=Path(__file__).resolve().parent
refs=['Pressure steady. Screen is green. Count the packets. Keep it clean.',
      "Write the limit where it's visible, keep a copy off the line.",
      "Is it fixed? The queue is clear. Is it done? We'll check next shift."]
def words(s):return re.findall(r"[a-z]+(?:'[a-z]+)?",s.lower())
def dist(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]
report={}
for take in ('original','current','trial'):
    report[take]={}
    for model in ('base','small'):
        d=json.loads((root/'build'/take/(model+'.json')).read_text())
        hooks=[bool(re.search(r'\bthe pipe says (?:who+|hoo+)\b',' '.join(words(d[n])))) for n in ('first','second','last')]
        lines=[dist(words(r),words(d[n])) for r,n in zip(refs,['intro','bridge','outro'])]
        report[take][model]=dict(hooks=hooks,word_edits=lines,pooled=sum(lines),words=sum(map(lambda r:len(words(r)),refs)))
print(json.dumps(report))
(root/'build/scores.json').write_text(json.dumps(report,indent=2))
