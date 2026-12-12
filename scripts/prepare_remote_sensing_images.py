"""Retain selected original NASA image bytes and source/usage evidence; no approval/publication."""
import hashlib,json,io
from pathlib import Path
import httpx
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];F=ROOT/'data/review/remote-sensing-2027';D=F/'image-candidates'
FEATURE='https://science.nasa.gov/earth/earth-observatory/how-to-interpret-a-false-color-satellite-image/'
YEAR='https://www.nasa.gov/missions/aqua/amazing-earth-satellite-images-from-2018/'
POLICY='https://www.nasa.gov/nasa-brand-center/images-and-media/'
BASE='https://assets.science.nasa.gov/content/dam/science/esd/eo/content-feature/falsecolor/images/'
CASES=[
('wave-properties',FEATURE,BASE+'wave_properties.png','NASA Earth Observatory · Robert Simmon','Government-authored wave diagram, not satellite imagery','course'),
('reflectance-spectra',FEATURE,BASE+'reflectance_spectra.png','NASA Earth Observatory','Illustrative spectral signatures; read original caption and graph units','course'),
('atmospheric-windows',FEATURE,BASE+'atmospheric_windows.png','NASA Earth Observatory','Atmospheric-transmission illustration; approximate regions, not an instrument bandpass table','course'),
('florida-natural',FEATURE,BASE+'florida_etm_2011314_321.jpg','NASA Earth Observatory · Matt Radcliff · USGS Landsat data','Feature caption identifies Landsat5. Natural color red/green/blue; do not infer mission from filename','course'),
('florida-swir',FEATURE,BASE+'florida_etm_2011314_742.jpg','NASA Earth Observatory · Matt Radcliff · USGS Landsat data','Same scene as natural image, SWIR/NIR/green mapped to red/green/blue; verify caption before using','course'),
('algeria-nir',FEATURE,BASE+'algeria_oli_2014001_nir.jpg','NASA Earth Observatory · Robert Simmon · USGS Landsat8 data','Landsat8 NIR/red/green composite; vegetation red, suspended-sediment water can appear blue','course'),
('algeria-swir',FEATURE,BASE+'algeria_oli_2014001_swir.jpg','NASA Earth Observatory · Robert Simmon · USGS Landsat8 data','Landsat8 SWIR/NIR/green composite; verify channel caption before use','course'),
('bangor-bands',FEATURE,BASE+'bangor_oli_2014040_red_swir_tir_720.jpg','NASA Earth Observatory','Landsat8 visible, SWIR and thermal comparison; preserve panel labels and exact source context','course'),
('ural-flood','https://www.nasa.gov/image-article/tracking-spring-flooding/','https://www.nasa.gov/wp-content/uploads/2024/04/uralriver-flood-oli2-20240413-lrg.jpg','NASA Earth Observatory · Landsat9 data','Ural River April13,2024; enhanced color, vegetation red and water blue-green','exam-1'),
('camp-fire',YEAR,'https://www.nasa.gov/wp-content/uploads/2018/12/campfire-resized_0.jpg','NASA Earth Observatory · Joshua Stevens · USGS Landsat data and NASA MODIS context','November8,2018 Landsat8 OLI visible and SWIR highlights; read panel labels and source context','exam-2'),
('padma-river',YEAR,'https://www.nasa.gov/wp-content/uploads/2018/12/padma-resized2.jpg','NASA Earth Observatory · USGS Landsat data','River imagery: verify exact acquisition/sensors and composite captions before question writing','exam-1'),
('yakutat-glacier',YEAR,'https://www.nasa.gov/wp-content/uploads/2018/12/yakutat-resized2.jpg','NASA Earth Observatory · USGS Landsat data','Glacier imagery: verify paired dates/sensors and legend before question writing','exam-2')]

def main():
 D.mkdir(parents=True,exist_ok=True);records=[]
 with httpx.Client(timeout=45,follow_redirects=True,headers={'User-Agent':'FieldstoneScienceOlympiad/1.0 (+https://science-olympiad.com; educational-content-audit)'})as c:
  pages={u:c.get(u)for u in {POLICY,*[v[1]for v in CASES]}}
  for u,r in pages.items():
   r.raise_for_status();(D/(hashlib.sha256(u.encode()).hexdigest()+'.html')).write_bytes(r.content)
  for key,page,url,credit,note,role in CASES:
   r=c.get(url);r.raise_for_status();assert r.headers.get('content-type','').startswith('image/')
   with Image.open(io.BytesIO(r.content))as im:w,h=im.size;assert w>=400 and h>=100,(key,w,h)
   sha=hashlib.sha256(r.content).hexdigest();path=D/(key+'-'+sha[:16]+('.png'if r.content.startswith(b'\x89PNG')else'.jpg'));path.write_bytes(r.content)
   records.append({'key':key,'file':str(path.relative_to(ROOT)),'source_url':page,'download_url':url,'sha256':sha,'source_sha256':hashlib.sha256(pages[page].content).hexdigest(),'source_html':str((D/(hashlib.sha256(page.encode()).hexdigest()+'.html')).relative_to(ROOT)),'width':w,'height':h,'attribution':credit,'context_to_verify':note,'intended_role':role,'usage_policy_url':POLICY,'usage_policy_sha256':hashlib.sha256(pages[POLICY].content).hexdigest(),'approval':False,'rights_boundary':'NASA credit and policy require actual source/third-party review; this record does not itself grant permission.'})
   print(json.dumps({'key':key,'dimensions':[w,h],'sha256':sha[:16]}),flush=True)
 (F/'image-candidates.json').write_text(json.dumps(records,indent=2)+'\n')
if __name__=='__main__':main()
