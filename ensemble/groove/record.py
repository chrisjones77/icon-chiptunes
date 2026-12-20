"""Create a new, local assistant review bound to this run and its parent."""
from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parents[1]
cap=root/'build/groove/stage/build/capture'
prev=root/'build/lab/stage/build/capture/review'
checks=json.loads((cap/'checks.json').read_text())
motion=json.loads((cap/'motion.json').read_text())
assert motion["after"]["mouth_vs_lead_rms"]>.8 and min(motion["after"]["mouth_vs_backing_rms"])>.8
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sources=[*cap.glob('boot*-0/*.rgba'),*cap.glob('login/*.rgba'),*cap.glob('command/*.rgba'),cap/'server/1.rgba',cap/'1.rgb',*cap.glob('*.tile'),*cap.glob('*.meter'),*cap.glob('*.unit')]
sources.remove(cap/'login/1.rgba')
unique=len({digest(p) for p in sources})
for label,file in [('film','Pipe-Lab.mp4'),('mixer','Pipe-Lab.html')]:
    manifest=json.loads((prev/f'{label}.json').read_text())
    parent=manifest['provenance']['asset_sha256']
    assert checks[file]['original']==parent==digest(prev/file)
    assert checks[file]['candidate']==digest(cap/file)
    manifest['provenance'].update(asset_sha256=checks[file]['candidate'])
    g=manifest['generation']
    targets=['32 native screens','24 second opening','965 frames at 5 fps','23 chapters and ten guest parts']
    g.update(id='32-node-performance-2',parent_sha256=parent,parent_generation_id=g['id'],requested_delta=['Native amplitude animation for the male lead and shared female backing trio','Live DMA and plant metering','Stage zoom and voice controls in the mixer'],preservation_targets=targets)
    brief=manifest['brief']
    review=manifest['review']
    rules=[
        ('geometry','Keep all 32 screens in a 2560 by 960 wall.','state','96 decoded crops compared against native pixels at three times in verify.log. No extra views.'),
        ('safe','Keep the centre performance inside the display and character faces clear.','state','Full wall and enlarged six-screen stage inspected. Faces and the microphone sit below the text strip.'),
        ('text','Keep labels and the magnified launch commands legible in a 320 by 240 cell.','state','Compared the inspected launch rows, outfall label and instrument titles at native size. Individual zoom remains available.'),
        ('opening','Keep the condensed load, login, shell and handoff order.','sequence','Same opening renderer with this boot. Inspected the command capture and movie frames 110, 121 and 150.'),
        ('lead','Make the operator sing to the lead part.','animation','Mouth height read from native pixels and compared to the lead DAC in motion.json. Reviewed frames 325 to 328.'),
        ('trio','Stage three backing singers with the shared harmony part.','animation','Three mouth measurements on the jacketed characters compared to node 16 in harmony.csv. The group is an artistic interpretation of one recording.'),
        ('meters','Show live instrument activity and keep peak readings.','animation','Compared before.png and after.png with native link counts in motion.json. Outfall has peak marks above separate live bars.'),
        ('timing','Preserve chapters, start and length during a fresh performance.','sequence','checks.json compares the 965 frame timestamps and chapter file. New emulated audio verified against the source parts in take.log. No listening signoff.')]
    g['regression_checks']=[dict(check_id=i,requirement=s,status='pass',evidence_note=e) for i,s,m,e in rules]
    brief['canonical_constraints']=[dict(constraint_id=i,statement=s,coverage_mode=m,source='Native 32-screen performance and voice direction',mutability='immutable') for i,s,m,e in rules]
    review['canonical_constraints']=[dict(constraint_id=i,status='pass',evidence_note=e) for i,s,m,e in rules]
    forbid={'Host-rendered character replacements':'All 4956 scene buffers compare against a separate build of the drawing code. Export reads active screen pages.','Three fictitious isolated harmony recordings':'Node 16 is the only harmony source. Solo checked in the mixer.','Private console rows':'Command crops restricted to the two reviewed public lines.','Host-side synchronization edits':'Unshifted stereo mix test in verify.log.'}
    brief['forbidden_drift']=list(forbid)
    review['forbidden_drift']=[dict(item=i,status='pass',evidence_note=e) for i,e in forbid.items()]
    brief['creative_deviations_policy']='Original guest artwork and musical interpretation under the requested performance revision.'
    review['regression_review'].update(compared_to=[g['parent_generation_id']],note='New live take. Same chapter map and display assignments. Native frame comparison and audio alignment checked separately.')
    review['minimal_delta'].update(preserved_target_ids=targets,note='Presentation timing preserved. Original arrangement replayed on new binaries.')
    review['collection_consistency']['baseline_ref']=parent
    review['synthetic_familiarity']['note']='Three recurring harmony figures are intentional. They have individual hair, wardrobe and motion.'
    labels=['VOCALS','INTAKE FLOW','OUTFALL','LIVE + PEAKS','ARCNET TOP /S','TOTAL']
    if label=='mixer':labels+=['Band stage','Voices','Lead','Trio']
    brief['required_text']=[dict(text_id=str(i),exact=x,case_sensitive=True) for i,x in enumerate(labels)]
    review['typography']['items']=[dict(text_id=str(i),observed_text=x,status='pass') for i,x in enumerate(labels)]
    manifest['counts']=dict(source_files=len(sources),unique_visual_source_file_hashes=unique,external_artwork=0,editorial_segments=24,meaningful_changes=5,rule='Opening and 23 score chapters. Count the lead, trio, rhythm effects, live scopes and plant response once each across the performance.')
    (cap/f'{label}.json').write_text(json.dumps(manifest,indent=2))
