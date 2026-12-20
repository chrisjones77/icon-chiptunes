from pathlib import Path
import json,hashlib
cap=Path(__file__).resolve().parents[1]/'build/lab/stage/build/capture'
out=cap/'review'
checks=json.loads((out/'checks.json').read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
sources=[*cap.glob('boot*-0/*.rgba'),*cap.glob('login/*.rgba'),*cap.glob('command/*.rgba'),cap/'server/1.rgba',cap/'1.rgb',*cap.glob('*.tile'),*cap.glob('*.meter'),*cap.glob('*.unit')]
sources.remove(cap/'login/1.rgba')
unique=len({sha(p) for p in sources})
for ext,name,label in [('mp4','Pipe-Lab.mp4','film'),('html','mixer','mixer')]:
    file='Pipe-Lab.'+ext
    constraints=[
    ('geometry','state','Keep the 2560 by 960 wall and 32 equal cells.','after.png frames 108 and 328 show four rows and eight columns. The offline mixer exposes 32 distinct node IDs.'),
    ('safe','state','Keep command ink inside the bezels.','comparison.png at 22 s shows node 24 moved clear of the bottom edge. Inspected the longest video commands on the wall.'),
    ('text','state','Make startup readable in a 320 by 240 cell or enlarged mixer view.','power.png and comparison.png show enlarged load and command lines. The full wall is for overview. Use zoom for fine text.'),
    ('boot','sequence','Show loading, login, launch and native graphics in that order.','after.png frames 24, 64, 108, 120, 122, 124 and 126. Node 46 has a partial logo in the source and proceeds to its own shell.'),
    ('handoff','animation','Replace each command with graphics independently.','Frames 120–126 show ARCNET TOP first, then meters, characters and tanks. The first cut previously blanked 31 screens.'),
    ('story','sequence','Retain the contradiction between high levels and a reassuring screen.','action.png at frames 305, 328, 335 and 670 shows self-check, full buffer, green monitor and capacity warning.'),
    ('timing','sequence','Preserve the 24 s music cue and every frame timestamp.','checks.json and coverage_check.py compare all 965 timestamps including frames 119, 120 and 121 at 5 fps. No listening approval inferred.')]
    forb={'Added graphics over guest displays':'Review of the opening code and before/after images shows only native crops, holds and bezel lines.','Public login secrets':'Login is pre-entry. Command crops are limited to rows 220–239 checked in commands.png.','New audio or timing correction':'Checksums match for copied AAC and decoded PCM. Both mixer files embed the same ten FLACs.'}
    texts=['Loading from the fileserver...','$ stty -edit','$ /pipe/pipe /pipe/r24 0','ARCNET TOP /S','TOTAL']
    targets=['32 native displays','5 fps frames 0–964','audio identity','performance from frame 130']
    record=dict(schema_version='1.5.0',artifact_id='PIPE-LAB-'+label,generation=dict(id='32-node-opening-1',parent_generation_id='32-node-original',parent_sha256=checks[name]['original'],requested_delta=['Enlarge native startup text','Stagger launch and hold shell to first graphics'],preservation_targets=targets,regression_checks=[dict(check_id=x,requirement=z,status='pass',evidence_note=e) for x,m,z,e in constraints]),
    artifact_type='other',brief=dict(subject='Local educational computer lab performance, '+label,canonical_constraints=[dict(constraint_id=x,coverage_mode=m,statement=z,source='32-monitor brief and opening review',mutability='immutable') for x,m,z,e in constraints],forbidden_drift=list(forb),required_text=[dict(text_id=str(i),exact=v,case_sensitive=True) for i,v in enumerate(texts)],technical_claims=[dict(claim_id='hardware',text='31 ICON2s plus a LEXICON in emulation',status='included',evidence_ref='Local lab receipt.txt, links.json and recorder source'),dict(claim_id='raw',text='All ARCNET traffic measured',status='excluded',evidence_ref=None)],creative_deviations_policy='Only the requested opening and its delivery encode change.'),
    provenance=dict(source_kind='local_emulator_capture',created_for_archive=False,asset_ref=file,asset_sha256=sha(out/file)),
    counts=dict(source_files=len(sources),unique_visual_source_file_hashes=unique,external_artwork=0,editorial_segments=2,meaningful_changes=3,rule='One opening and one retained performance. Count the loading wave, the enlarged staggered commands and the independent handoff once each. Identical source files count once.'),
    review=dict(reviewer_kind='assistant',reviewer='Codex visual review',decision='hold',
    artifact_type_fit=dict(status='pass',note='Desktop wall with individual zoom in the companion mixer. No phone typography claim.'),
    canonical_constraints=[dict(constraint_id=x,status='pass',evidence_note=e) for x,m,z,e in constraints],
    forbidden_drift=[dict(item=x,status='pass',evidence_note=e) for x,e in forb.items()],
    regression_review=dict(status='pass',compared_to=['32-node-original'],note='before.png, after.png and checks.json. Performance re-encoded at frames 130–370. Frames 371–964 match exactly.'),
    minimal_delta=dict(status='pass',preserved_target_ids=targets,note='Opening uses original guest images. No new workstation or musical content.'),
    synthetic_familiarity=dict(status='pass',unrequested_recurring_elements_checked=['extra characters','duplicate props'],note='Repetition of ICON consoles is intentional. Character scenes follow the recorded performance.'),
    reference_fidelity=dict(status='not_applicable',reference_ids=[],deidentification_review='No external reference subjects. Local-only capture.'),
    technical_evidence=dict(status='pass',included_claim_ids=['hardware'],excluded_claim_ids=['raw'],fictional_labelled_claim_ids=[]),
    typography=dict(status='pass',items=[dict(text_id=str(i),observed_text=v,status='pass') for i,v in enumerate(texts)]),
    collection_consistency=dict(status='pass',collection_id='PipeLab',baseline_ref=checks[name]['original'],dimensions_checked=['layout','native palette','cue order']),
    creative_deviations=dict(status='not_applicable',items=[])))
    assert record['provenance']['asset_sha256']==checks[name]['candidate']
    (out/(label+'.json')).write_text(json.dumps(record,indent=2))
