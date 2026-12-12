"""Blind visible-feature check and exact source/rights binding for retained micrographs."""
import io,json,os,time,hashlib
from concurrent.futures import ThreadPoolExecutor,as_completed
from PIL import Image
from pypdf import PdfReader
from dotenv import dotenv_values
from app.services.botany_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.review_rm_course_bridge import digest

def source_binding(record, pdf):
 raw=(ROOT/record['file']).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==record['sha256']
 assert hashlib.sha256((FOLDER/'scientific/inanimate-life-2022.pdf').read_bytes()).hexdigest()==record['source_pdf_sha256']
 matches=[im for im in pdf.pages[record['source_pdf_page']-1].images if hashlib.sha256(im.data).hexdigest()==record['source_embedded_image_sha256']]
 assert len(matches)==1
 source=matches[0].image;extracted=Image.open(io.BytesIO(raw))
 assert source.size==extracted.size and source.mode==extracted.mode
 assert hashlib.sha256(source.tobytes()).hexdigest()==record['extracted_pixel_sha256']
 assert source.tobytes()==extracted.tobytes()
 return {'pdf_file_sha256_verified':True,'embedded_object_sha256_verified':True,'extracted_pixels_identical':True,'identity_role':'Source-reported species context, not a genus identification demanded from pixels.'}

def image_review_input(r,pdf,rights):
 return {'protocol':'botany-image-source-2027-v4-explicit-field-boundary-check','deterministic_verification':source_binding(r,pdf),'record':r,'rights_evidence':rights,'review_boundary':'Python has independently recomputed and verified the PDF, embedded object and identical extracted pixel bindings. Evaluate biological consistency and exact rights evidence; a model is not asked to recompute hashes. Species names here are reported by the source caption, not claimed identifiable from the micrograph alone.','verification_boundary':'The record binds the exact extracted embedded image to the checksum-verified publisher-deposited PDF by PDF page and embedded-image/pixel hashes. Read PDF page and printed book page as separate fields, not contradictory numbers. Source captions establish context; blind pixel description establishes what a student may infer. A cropped section need not establish a genus or whole-organ geometry. Chapter8media attributions explicitly identify the BCCBioscience images as CC0; book default is CC BY-SA4.0 except where otherwise noted. Root image credit identifies the source publication/annotations, not an independently verified original photographer. Check source-specific exceptions; do not demand a redundant image-specific grant if the supplied default license covers unexcepted book content. Never claim humanSMEapproval.'}

def retained_rights(pdf):
 return 'PDF page numbering is one-based; printed page is PDF page minus8.\n'+'\n'.join(pdf.pages[n].extract_text()or''for n in [3,151,820,821,822])

def require_images(keys):
 records=json.load(open(FOLDER/'image-candidates.json'));report=json.load(open(FOLDER/'image-review/review.json'))['checks'];pdf=PdfReader(FOLDER/'scientific/inanimate-life-2022.pdf');rights=retained_rights(pdf)
 for key in keys:
  record=next(r for r in records if r['key']==key);sha=digest(image_review_input(record,pdf,rights));r=report[key]
  assert r.get('passed')is True and r.get('input_sha256')==sha,('Failed/stale image audit',key)
 return True

def model_json(provider, *args, **kwargs):
 for attempt in range(3):
  try:return provider.generate_json_vision(*args, **kwargs)
  except Exception as exc:
   if attempt==2 or not any(x in str(exc) for x in ['500','502','503','timed out','Connection reset']):raise
   time.sleep(2*(attempt+1))

def main():
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider();records=json.load(open(FOLDER/'image-candidates.json'));pdf=PdfReader(FOLDER/'scientific/inanimate-life-2022.pdf');rights=retained_rights(pdf);out=FOLDER/'image-review';out.mkdir(exist_ok=True);report=json.load(open(out/'review.json'))if(out/'review.json').exists()else{'checks':{}}
 def run(r):
  payload=image_review_input(r,pdf,rights);sha=digest(payload);old=report['checks'].get(r['key'],{})
  if old.get('input_sha256')==sha and old.get('passed'):return r['key'],old
  raw=(ROOT/r['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];im=Image.open(io.BytesIO(raw)).convert('RGB');b=io.BytesIO();im.save(b,format='JPEG',quality=95);photo=b.getvalue()
  blind=model_json(provider,'Describe only the visible tissue architecture in this plant micrograph. No intended identity or source name has been supplied. ReturnJSON {visible_features:[str],best_supported_structure:str,identification_limits:[str],legible:bool}. Distinguish a whole stem/leaf/root section from a cropped vascular bundle or longitudinal conducting elements. Do not infer physical size without scale or treat stain colors as chemistry. Check every edge: describe a partial section if its outer boundary reaches the image edge; do not claim a complete circumference from a cropped field.',json.dumps({'public_context':'Real stained plant section. No scale supplied. Determine whether the field crops any boundary; do not describe a whole organ or continuous complete circumference unless that boundary is fully visible.'}),[photo],mime='image/jpeg',timeout=180).payload
  critique=model_json(provider,'Verify the supplied image identity/context and licensing claims against actual pixels, exact retained source-page text and rights evidence. Sourcecreditisnotblindidentityevidence. Do not expandwhatcanbeasked beyondvisiblearchitecture. Label ifonlypartofsection, no magnification/scaleinvention. ReturnJSON {passed:bool,errors:[str],identity_supported:bool,rights_supported:bool,limitations:[str]}. This is automatedevidenceonly, neverhumanapproval.',json.dumps({**payload,'independent_visible_features':blind},ensure_ascii=False),[photo],mime='image/jpeg',timeout=180).payload
  result={'input_sha256':sha,'blind':blind,'critique':critique,'passed':blind.get('legible')is True and critique.get('passed')is True and critique.get('identity_supported')is True and critique.get('rights_supported')is True and not critique.get('errors'),'model':provider.model};(out/(r['key']+'-'+sha+'-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n');return r['key'],result
 with ThreadPoolExecutor(max_workers=3)as pool:
  jobs={pool.submit(run,r):r for r in records}
  for job in as_completed(jobs):
   r=jobs[job]
   try:key,result=job.result()
   except Exception as exc:key=r['key'];result={'passed':False,'error':str(exc)}
   report['checks'][key]=result;(out/'review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'image':key,'passed':result['passed'],'errors':result.get('critique',{}).get('errors'),'error':result.get('error')}),flush=True)
if __name__=='__main__':main()
