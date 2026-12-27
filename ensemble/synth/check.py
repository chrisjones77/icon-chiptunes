"""Check every event list, the fresh reference render, and captured guest receipts."""
import hashlib,json,subprocess as sp
from pathlib import Path
import numpy as np
b=Path(__file__).resolve().parents[1]/'build/synth'
cap=b/'stage/build/capture'
mix=json.loads((cap/'mix.json').read_text())
receipts=(cap/'receipt.txt').read_text().splitlines()
assert len(mix['roles'])==10 and mix['delay_samples']==[0]*10
report=[]
for i,role in enumerate(mix['roles']):
    node=role['node']
    score=(b/f'p{i}').read_bytes()
    assert len(score)==24576 and score[8*role['events']:][:8]==b'\xff'*8
    repeat=sp.run([b/'ref',str(i)],input=score,capture_output=True,check=True)
    assert repeat.stdout==(b/f'oracle{i}.pcm').read_bytes()
    peak,count=map(int,repeat.stderr.split())
    assert peak==role['peak'] and count==role['events']
    receipt=next(x for x in receipts if x.startswith(f'NODE {node} '))
    assert 'ticks=3304 ' in receipt and f'notes={count} ' in receipt and receipt.endswith('error=0')
    corr=[m[0] for m in role['match_and_lag_samples']]
    report.append(dict(node=node,part=role['name'],events=count,windows=len(corr),
                       min_correlation=min(corr),median_correlation=float(np.median(corr)),
                       score_sha256=hashlib.sha256(score).hexdigest()))
assert sum(r['events'] for r in report)==9464
assert not list(b.rglob('*.wav'))
assert 'TOP reports=415 reads=8260 error=0' in receipts
print('10 deterministic reference matches, 9464 attacks, 8260 meter messages')
(b/'synthesis.json').write_text(json.dumps(dict(start_spread_us=mix['spread_us'],roles=report),indent=2))
