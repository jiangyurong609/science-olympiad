"""Retain primary references for the exact 2027 B Circuit Lab rewrite; no publishing."""
import hashlib,io,json,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'data/review/academic-expansion-2027/scientific-sources'
PHYSICS='https://openstax.org/books/college-physics-2e/pages/'
SECTIONS=['18-1-static-electricity-and-charge-conservation','18-2-conductors-and-insulators','18-3-coulombs-law','18-4-electric-field-concept-of-a-field-revisited','19-1-electric-potential-energy-potential-difference','20-1-current','20-2-ohms-law-resistance-and-simple-circuits','20-3-resistance-and-resistivity','20-4-electric-power-and-energy','20-5-alternating-current-versus-direct-current','20-6-electric-hazards-and-the-human-body','21-1-resistors-in-series-and-parallel','21-2-electromotive-force-terminal-voltage','21-3-kirchhoffs-rules','21-4-dc-voltmeters-and-ammeters']
EXTRA=['https://www.ti.com/lit/ds/symlink/sn74hc00.pdf','https://www.ti.com/lit/ds/symlink/sn74hc151.pdf','https://www.ti.com/lit/ds/symlink/sn74hc283.pdf','https://www.nist.gov/si-redefinition/ampere/ampere-history']
def fetch(url):
 r=httpx.get(url,follow_redirects=True,timeout=35);r.raise_for_status()
 if '.pdf'in url:
  pages=PdfReader(io.BytesIO(r.content)).pages;text='\n'.join(p.extract_text()or''for p in pages[:10]);title='Texas Instruments '+url.rsplit('/',1)[-1]+' manufacturer datasheet (first ten pages)'
 else:
  soup=BeautifulSoup(r.content,'html.parser');main=soup.find('main')or soup.body;assert main
  for node in main.select('script,style,nav,header,footer,aside,form'):node.decompose()
  text=main.get_text('\n',strip=True);title=soup.title.get_text(' ',strip=True)
 assert len(text)>700 and not any(x in text[:500]for x in ['Checking your browser','Just a moment'])
 file=hashlib.sha256(url.encode()).hexdigest()+'.txt';(CACHE/file).write_text(text)
 return {'url':url,'title':title,'status':200,'usable':True,'sha256':hashlib.sha256(r.content).hexdigest(),'text_file':file,'use_boundary':'Factual scientific/manufacturer reference only. Original explanations, exercises and diagrams; no externally licensed photos or literary passages copied. The 2027 B manual excludes much of the broader reference material, including capacitors/inductors, AC circuit theory and advanced logic.'}
def main():
 index=json.load(open(CACHE/'index.json'));out=ROOT/'data/review/circuit-lab-2027/scientific';out.mkdir(parents=True,exist_ok=True);results=[]
 with ThreadPoolExecutor(max_workers=4)as pool:
  jobs={pool.submit(fetch,u):u for u in [*[PHYSICS+s for s in SECTIONS],*EXTRA]}
  for future in as_completed(jobs):
   url=jobs[future]
   try:r=future.result();index[url]=r;results.append(r);(CACHE/'index.json').write_text(json.dumps(index,indent=2)+'\n');print(json.dumps({'url':url,'usable':True}),flush=True)
   except Exception as exc:results.append({'url':url,'usable':False,'error':str(exc)});print(json.dumps({'url':url,'usable':False,'error':str(exc)}),flush=True)
 (out/'source-index.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
