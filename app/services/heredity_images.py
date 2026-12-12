"""Unchanged CDC chromosome photographs; learning and exam images remain separate."""
import hashlib,json
from pathlib import Path
from app.services.heredity_content import ROOT,FOLDER,MEDIA

ROWS={
 'learning-deletion':(12503,'CDC / Dr. Allan Ebbin','The labelled group D contains three chromosome pairs. The source annotation identifies a partial long-arm deletion; do not infer a clinical outcome or a precise breakpoint from this image.'),
 'exam-arranged':(15086,'CDC / Suzanne Trusler','Chromosomes have been arranged in numbered homolog pairs from a metaphase spread. The original source circles pair 17 and identifies an inversion; count/arrangement and structural-change questions must not infer a sex-chromosome complement that is unclear in this rendition.'),
 'exam-spread':(19555,'CDC / Dr. Laine','Unarranged metaphase chromosomes from peripheral blood. The source reports 46 chromosomes, but the question should not demand exact image counting at this rendition; assess preparation, visible condensation, pairing workflow or limits instead.')}

def chromosome_photo(key,*,learning=False):
 ident,credit,observations=ROWS[key]
 if learning!=(key=='learning-deletion'):raise ValueError('Training and assessment photographs are distinct')
 rows=json.loads((FOLDER/'karyotypes/download-manifest.json').read_text());row=next(r for r in rows if r['id']==ident);path=ROOT/row['file'];raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
 if learning:
  MEDIA.mkdir(exist_ok=True,parents=True);path=MEDIA/(row['sha256'][:20]+'.jpg')
  if not path.exists():path.write_bytes(raw)
 else:
  folder=FOLDER/'exam-figures';folder.mkdir(exist_ok=True)
  path=folder/(row['sha256']+'.jpg')
  if not path.exists():path.write_bytes(raw)
 from PIL import Image
 width,height=Image.open(path).size
 result={'file':str(path.relative_to(ROOT)),'sha256':row['sha256'],'width':width,'height':height,'content_type':'image/jpeg','kind':'figure','attribution':credit+'; free source: CDC Public Health Image Library','license':'Public domain','alt':'Original chromosome photograph. Use only the arrangement, annotations and structures actually visible.'}
 if learning:result.update(url='/static/media/heredity-2027/'+path.name,source_url=row['source_url'],license_url=row['source_url'],alt='CDC annotated chromosome panel showing a partial long-arm deletion in group D; compare the two members of the indicated pair.')
 return result
