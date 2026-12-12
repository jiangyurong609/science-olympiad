"""Retain candidate original space images privately; publication requires visual/license review."""
import hashlib,json,io
from pathlib import Path
import httpx
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1];FOLDER=ROOT/'data/review/solar-2027';OUT=FOLDER/'photo-candidates';OUT.mkdir(exist_ok=True)
PICKS={'venus':['PIA00478','PIA00252','PIA00257'],'mars':['PIA24923','PIA24802','PIA25173'],'ganymede':['PIA00706','PIA00278','PIA00580'],'europa':['PIA17737','PIA00723','PIA00502'],'enceladus':['PIA17129','PIA07758','PIA07759'],'titan':['PIA01943','PIA08630','PIA12162']}
known={i['data'][0]['nasa_id']:i for v in json.load(open(FOLDER/'image-candidates.json')).values()for i in v['collection']['items']}
def fetch(pair):
 world,pid=pair;manifest=OUT/(pid+'.json')
 if manifest.exists():return json.load(open(manifest))
 with httpx.Client(timeout=45,follow_redirects=True)as c:
  entry=known.get(pid)
  if not entry:
   r=c.get('https://images-api.nasa.gov/search',params={'nasa_id':pid,'media_type':'image'});r.raise_for_status();entry=next(i for i in r.json()['collection']['items']if i['data'][0]['nasa_id']==pid)
  meta=entry['data'][0];url=entry['links'][0]['href'];r=c.get(url);r.raise_for_status();raw=r.content;im=Image.open(io.BytesIO(raw))
  if min(im.size)<550:
   sources=c.get('https://images-api.nasa.gov/asset/'+pid);sources.raise_for_status();urls=[i['href']for i in sources.json()['collection']['items']if i['href'].endswith('~orig.jpg')];assert urls,pid;url=urls[0];r=c.get(url);r.raise_for_status();raw=r.content;im=Image.open(io.BytesIO(raw))
  assert max(im.size)>=600 and len(raw)<15_000_000,(pid,im.size,len(raw))
  file=OUT/(pid+'.jpg');file.write_bytes(raw);record={'world':world,'nasa_id':pid,'source_url':'https://images.nasa.gov/details/'+pid,'download_url':url,'file':str(file.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'width':im.width,'height':im.height,'title':meta['title'],'description':meta.get('description',''),'attribution':meta.get('secondary_creator')or meta.get('photographer')or'NASA','metadata':meta,'license_review':'pending; NASA hosting alone does not establish third-party rights','visual_review':'pending'};manifest.write_text(json.dumps(record,indent=2)+'\n');return record
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=3)as pool:
  for r in pool.map(fetch,[(w,p)for w,ids in PICKS.items()for p in ids]):print(json.dumps({k:r[k]for k in ['world','nasa_id','width','height','attribution']}),flush=True)
