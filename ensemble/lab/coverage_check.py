from pathlib import Path
import subprocess as sp,hashlib,json,base64,re
b=Path(__file__).resolve().parents[1]/'build/lab/stage/build/capture'
out=b/'review'
def ff(*args):
    return sp.check_output(['ffmpeg','-xerror','-v','error',*args])
def sha(data):return hashlib.sha256(data).hexdigest()
report={}
for name in ['Pipe-Lab.mp4','display.mp4']:
    a=b/name;c=out/name
    def timing(p):
        return sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=pts_time','-of','csv=p=0',p]).decode().replace(',','').split()
    times=timing(a)
    assert times==timing(c)==[f'{i/5:.6f}' for i in range(965)]
    def hashes(p):
        return [x.split(',')[-1] for x in ff('-i',p,'-an','-f','framemd5','-').decode().splitlines() if not x.startswith('#')]
    orig,edit=hashes(a),hashes(c)
    assert len(edit)==len(orig)==965 and orig[371:]==edit[371:]
    ps=out/(name+'.psnr')
    ff('-ss','26','-i',a,'-ss','26','-i',c,'-filter_complex',f'[0:v][1:v]psnr=stats_file={ps}','-an','-f','null','-')
    vals=[float(x) for x in re.findall(r'psnr_avg:([\d.inf]+)',ps.read_text())]
    assert len(vals)==835 and min(vals)>38,min(vals)
    report[name]=dict(original=sha(a.read_bytes()),candidate=sha(c.read_bytes()),frames=965,identical_tail_frames=594,min_psnr_db_from_frame_130=min(vals))
    if name.startswith('Pipe'):
        for mode in ('copy','pcm_s16le'):
            def audio(p):return sha(ff('-i',p,'-vn','-c:a',mode,'-f','adts' if mode=='copy' else 's16le','-'))
            v=audio(a)
            assert v==audio(c)
            report[mode]=v
for folder in [b,out]:
    data=(folder/'Pipe-Lab.html').read_text()
    assert base64.b64encode((folder/'display.mp4').read_bytes()).decode() in data
    for i in range(10):assert base64.b64encode((b/f'{i}.flac').read_bytes()).decode() in data
report['mixer']={'original':sha((b/'Pipe-Lab.html').read_bytes()),'candidate':sha((out/'Pipe-Lab.html').read_bytes()),'identical_flac_tracks':10}
(out/'checks.json').write_text(json.dumps(report,indent=2))
print(report)
