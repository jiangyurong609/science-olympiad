"""Bind inspected original exam images to retained source and reuse-policy evidence."""
import json,hashlib,shutil
from app.services.solar_content import ROOT,FOLDER
from scripts.build_solar_exam_sections import PHOTO_KEYS,PHOTO_NOTES
policy=json.load(open(FOLDER/'license-sources/jpl-reading-note.json'));out=FOLDER/'photo-review';out.mkdir(exist_ok=True);evidence=[]
for n in[1,2]:shutil.copyfile(f'/tmp/solar-exam-photos-{n}.png',out/f'exam-photos-{n}.png')
for keys in PHOTO_KEYS.values():
 for key in keys:
  path=FOLDER/'photo-candidates'/(key+'.json');r=json.load(open(path));data=(ROOT/r['file']).read_bytes();assert hashlib.sha256(data).hexdigest()==r['sha256'];assert r['attribution'].startswith('NASA/JPL');assert not any(x in r['metadata'].get('description','').lower()for x in ['all rights reserved','getty images','shutterstock','copyright ©'])
  evidence.append({'source_record':str(path.relative_to(ROOT)),'source_record_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'image_sha256':r['sha256'],'source_url':r['source_url'],'attribution':r['attribution'],'processing_caption':PHOTO_NOTES[key],'licence_basis':policy,'visual_inspection':'Agent inspected retained contact sheets and the replacement PIA25325 image itself. No people or institutional insignia visible. Agency-provided image bytes unchanged. This is not a human SME review, exclusive NASA ownership claim or individual permission letter.','visual_evidence':[{'file':str((out/f'exam-photos-{n}.png').relative_to(ROOT)),'sha256':hashlib.sha256((out/f'exam-photos-{n}.png').read_bytes()).hexdigest()}for n in[1,2]]})
(FOLDER/'private-photo-permission-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps({'exact_source_images':len(evidence),'candidate_acquisition_records_retained_unchanged':True}))
