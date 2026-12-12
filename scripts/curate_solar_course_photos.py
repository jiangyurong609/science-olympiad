"""Copy visually inspected teaching images with source, policy and credit evidence."""
import hashlib,json,shutil
from pathlib import Path
import httpx
from bs4 import BeautifulSoup
from app.services.solar_content import ROOT,FOLDER
CANDIDATES=FOLDER/'photo-candidates';PUBLIC=ROOT/'app/static/media/solar-2027';PUBLIC.mkdir(exist_ok=True,parents=True)
policies={'nasa':'https://www.nasa.gov/nasa-brand-center/images-and-media/','jpl':'https://www.jpl.nasa.gov/jpl-image-use-policy/','esa':'https://creativecommons.org/licenses/by-sa/3.0/igo/'}
license_dir=FOLDER/'license-sources';license_dir.mkdir(exist_ok=True);proof={}
for name,url in policies.items():
 if name=='jpl':
  # Direct HTTP retrieval returned 403. This is a paraphrased reading note,
  # not a fabricated HTTP response, full policy capture, or permission letter.
  note={'url':url,'access_method':'Public web source reader, 2026-11-30; direct local HTTP returned403','summary':'JPL permits reuse unless an exception is stated. Preserve caption credit and imply no endorsement. Logos, identifiable persons and third-party ownership require separate attention. Caption notices control third-party restrictions. Selected educational spacecraft images contain no logos or persons; their retained metadata was inspected for ownership restrictions.','source_location':'JPL Image Use Policy, policy body and Special Cases, public reader lines7–18','evidence_type':'Agent paraphrase of policy read; not full policy text or image-specific authorization'}
  path=license_dir/'jpl-reading-note.json';path.write_text(json.dumps(note,indent=2)+'\n');proof[name]={'url':url,'evidence_type':note['evidence_type'],'note_file':str(path.relative_to(ROOT)),'note_sha256':hashlib.sha256(path.read_bytes()).hexdigest()};continue
 if name=='esa':
  path=CANDIDATES/'comet67p-primary-source.txt';text=path.read_text();assert 'CC BY-SA 3.0 IGO'in text
  proof[name]={'url':url,'evidence_type':'Explicit licence notice on retained original ESA image page','text_file':str(path.relative_to(ROOT)),'text_sha256':hashlib.sha256(path.read_bytes()).hexdigest()};continue
 r=httpx.get(url,follow_redirects=True,timeout=30);r.raise_for_status();soup=BeautifulSoup(r.text,'html.parser');main=soup.find('main')or soup.body;text=main.get_text('\n',strip=True);path=license_dir/(name+'.txt');path.write_text(text);proof[name]={'url':url,'sha256':hashlib.sha256(r.content).hexdigest(),'text_sha256':hashlib.sha256(text.encode()).hexdigest(),'text_file':str(path.relative_to(ROOT))}
photos={};evidence=[]
def add(lesson,key,label,note,alt):
 record=json.load(open(CANDIDATES/(key+'.json')));raw=(ROOT/record['file']).read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==record['sha256']
 if key=='comet67p-primary':
  source=(CANDIDATES/'comet67p-primary-source.txt').read_text();assert 'CC BY-SA 3.0 IGO'in source and 'ESA/Rosetta/NAVCAM'in source
  credit='European Space Agency — ESA/Rosetta/NAVCAM';license='CC BY-SA 3.0 IGO';policy='esa'
 elif key=='bennu-primary':credit='NASA/Goddard/University of Arizona';license='NASA media usage policy';policy='nasa'
 else:
  meta=record['metadata'];assert not any(t in meta.get('description','').lower()for t in ['copyright ©','all rights reserved','getty images','shutterstock'])
  credit=record['attribution'];assert credit.startswith('NASA/JPL'),credit;license='NASA/JPL image-use policy';policy='jpl'
 target=PUBLIC/(sha[:20]+'.jpg')
 if target.exists():assert target.read_bytes()==raw
 else:shutil.copyfile(ROOT/record['file'],target)
 image={'url':'/static/media/solar-2027/'+target.name,'file':str(target.relative_to(ROOT)),'sha256':sha,'width':record['width'],'height':record['height'],'kind':'photo','content_type':'image/jpeg','label':label,'alt':alt,'note':note+' Source image bytes unchanged.','attribution':credit,'license':license,'license_url':policies[policy],'source_url':record['source_url'],'purpose':'note'}
 photos.setdefault(lesson,[]).append(image);evidence.append({'image_sha256':sha,'source_record':str((CANDIDATES/(key+'.json')).relative_to(ROOT)),'policy':proof[policy],'decision':'Agent inspected source metadata, credit and policy; no subject-expert or exclusive NASA ownership claim. NASA/JPL material used under the cited public-use policy, not labeled CC0. ESA licence notice retained with direct link and original bytes.','visual_review':'Inspected original image or retained contact sheet; preserve natural proportions and distinguish reconstructions/radar from optical photography.'})
add('venus','PIA00252','Venus: radar-derived surface reconstruction','Processed radar data displayed as a computer-generated globe; these are not natural surface colors.','Radar-derived global reconstruction showing broad Venus surface patterns in false color')
add('mars','PIA24923','Mars: Jezero delta and rover context','Annotated orbital map; labels identify the delta and surface route rather than an unlabelled identification challenge.','Annotated orbital image showing Jezero delta, crater floor and a rover route')
add('jovian-oceans','PIA17737','Europa: intersecting surface ridges','A processed spacecraft surface image; appearance alone does not establish an ocean or biological activity.','Intersecting bright and dark linear ridges on an icy surface')
add('jovian-oceans','PIA00706','Ganymede: global spacecraft view','Bright and dark terrain are visible; an ocean inference also needs geophysical and compositional evidence.','Grayscale global view of Ganymede with contrasting bright and dark terrain')
add('saturn-habitats','PIA17129','Enceladus: backlit plume','The plume is illuminated by the Sun while reflected Saturn light helps reveal the moon. The image does not measure plume composition.','A small illuminated icy moon with a visible plume against dark space')
add('saturn-habitats','PIA01943','Titan: radar-dark lake shapes','Brightness represents radar return, not natural color. Other observations and physical context are needed to infer composition.','Cassini radar image with dark irregular lake-shaped regions and brighter surrounding terrain')
add('small-bodies','bennu-primary','Bennu: OSIRIS-REx image mosaic','A mosaic of spacecraft observations; visible rocks and texture do not by themselves identify organic chemistry or past water.','Bennu image mosaic showing a rocky, boulder-strewn asteroid surface')
add('small-bodies','comet67p-primary','67P: Rosetta navigation-camera image','Original ESA source file, unmodified. The two-lobed appearance constrains shape; chemical composition requires additional measurements.','Grayscale spacecraft view of a two-lobed comet nucleus')
(FOLDER/'photos.json').write_text(json.dumps(photos,indent=2)+'\n');(FOLDER/'photo-permission-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n');print(json.dumps({'teaching_photos':len(evidence),'lessons_with_photos':len(photos)}))
