"""Import the owner's UT B/C paper as a complete UNPUBLISHED Division B exam.

Vision transcription is retained verbatim; explicit source-key overlays resolve
numbering, the 108/115 cover typo and a chart-extrapolation grading limitation.
Dry-run by default. Production writes require --apply and SOPLAT_PROD_WRITE=1.
Rollback retires the new draft, retaining every question and any student work.
"""
import argparse,copy,hashlib,itertools,json,os,re
from pathlib import Path
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from app.core.database import Base
from app.models.entities import Event,Source,Exam,ExamItem,AuditLog
from app.services.past_test_import import build_questions,build_exam,_snapshot
from app.services.scoring import is_gradeable
ROOT=Path(__file__).resolve().parent.parent
FOLDER=ROOT/'data/review/ut-dynamic-planet-2026';OUT=ROOT/'output/ut-dynamic-planet-2026'
PDF_DIR=Path.home()/'Downloads/Dynamic Planet B_C'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def label(value):return re.sub('[^0-9a-z]','',value.lower()).lstrip('0')
TOPICS={
'hydrologic_cycle':[9,22,31,37,46,51], 'climatic_controls':[3,24,28,41],
'drainage_networks':[7,10,19,26,34,43,48], 'rivers_streams':[1,4,13,14,17,20,23,27,30,33,36,39,42,45,47,49,50,53,55,56],
'groundwater':[2,18,25,32,44,52,59], 'karst':[11,29], 'lakes':[5,6,15,21,35,38,58],
'floods_hydrographs':[8,16,40,54], 'paleohydrology':[12,57], 'wetlands':[60]}
def source_prompts():
    """Read every multipart setup directly from the source text, not model recall."""
    import subprocess
    text=subprocess.check_output(['pdftotext','-layout',str(PDF_DIR/'[EXAM] 2026 UT Invitational Dynamic Planet.pdf'),'-'],text=True).replace('\u200b','')
    text='\n'.join(line for line in text.splitlines()if not line.strip().startswith(('2026 UT Invitational','***CLASS SET:','Image taken from')))
    parents=list(re.finditer(r'(?m)^\s*(5[1-9]|60)\.\s*\((\d+)\s*pts\)\s*',text))
    assert len(parents)==10
    result={}
    for j,parent in enumerate(parents):
        number=parent.group(1);block=text[parent.end():parents[j+1].start()if j+1<len(parents)else len(text)]
        parts=list(re.finditer(r'(?m)^\s*([a-d])\.\s*\((\d+)\s*pts?\)\s*',block))
        assert len(parts)==(3 if number=='56'else 4),(number,len(parts))
        context=' '.join(block[:parts[0].start()].split())
        for k,part in enumerate(parts):
            body=' '.join(block[part.end():parts[k+1].start()if k+1<len(parts)else len(block)].split())
            result[number+part.group(1)]={'context':context,'body':body,'points':int(part.group(2))}
    assert len(result)==39
    return result

def prepare():
 raw=json.loads((OUT/'vision-extraction.json').read_text());overlay=json.loads((FOLDER/'key-overlay.json').read_text())
 # These figures already contain their own labels. Do not stamp model-read
 # captions over the chart title or aquifer drawing. Crop original PDF bytes.
 from app.services.vision_import import render_pdf,crop_region
 pdf=(PDF_DIR/'[EXAM] 2026 UT Invitational Dynamic Planet.pdf').read_bytes()
 pages=render_pdf(pdf,tag_figures=False)
 for page_no in (11,13):
  figs=pages[page_no-1].figures;assert len(figs)==1
  original,_,_=crop_region(pdf,page_no,figs[0].bbox)
  path=ROOT/f'app/static/media/dynamic-planet-b-real/exam-2026-ut-invitational-dynamic-planet-p{page_no}-F1.jpg';path.write_bytes(original)
 manifest_path=ROOT/'app/static/media/dynamic-planet-b-real/manifest.json'
 assets_manifest=json.loads(manifest_path.read_text())
 for asset in assets_manifest['papers']['exam-2026-ut-invitational-dynamic-planet']['figures']:
  asset['sha256']=sha((manifest_path.parent/asset['file']).read_bytes());asset['specimen_label']='';asset['crop_note']='Original PDF crop; no added label overlay.'
 manifest_path.write_text(json.dumps(assets_manifest,indent=1))
 rows=copy.deepcopy(raw['items']);by={}
 for r in rows:
  k=label(r['label'])
  if k in ('60ai','60aii'):
   continue
  assert k not in by,('Duplicate source item',k)
  by[k]=r
 if '60a'not in by:
  pieces=[r for r in rows if label(r['label'])in('60ai','60aii')];assert len(pieces)==2
  by['60a']=copy.deepcopy(pieces[0]);by['60a']['stem']='Wetlands are areas where the soil is saturated or covered by shallow water for at least part of the year. They are among the most productive ecosystems on Earth.\nName the type of wetland described in each case:\ni. A wetland dominated by grasses, reeds, and cattails\nii. A wetland dominated by trees and woody shrubs'
 expected={str(n)for n in range(1,51)}|set(overlay['written']);assert set(by)==expected,{'missing':sorted(expected-set(by)),'extra':sorted(set(by)-expected)}
 fixes=[];prompts=source_prompts()
 for k,r in by.items():
  holds=r.get('hold_reasons')or[]
  if k=='50' and holds==['visual_stem_without_figure']:
   r['figures']=list(by['55a']['figures']);r['hold_reasons']=[];fixes.append({'label':k,'reason':'Attach the original Hjulström diagram printed on page 11, explicitly named by question 50.'})
  elif k=='55a' and holds==['answer_in_stem']:
   r['hold_reasons']=[];fixes.append({'label':k,'reason':'Competence and capacity are both intentional alternatives printed in the original question, not an injected answer; restore the official key.'})
  n=int(re.match(r'\d+',k)[0]);r['label']=k;r['source_number']=n
  if n<=50:
   chosen=overlay['mc_letters'][n-1];r['points']=1
   if n==24:
    options=['E. Evaporite deposits','F. Perennial gaining streams','G. Playas','H. Losing (influent) streams']
    r.update(question_type='short_answer',choices=[],correct_index=None,reference_answer='E, G, H',accepted=[s.join(p)for p in itertools.permutations('EGH')for s in [', ', ',', ' ']],acceptance_notes='Award 1 point only for all three correct selections (E, G and H), with no F. Accept equivalent written names. No partial credit. This is a select-all question in the source.')
    r['stem']='24. Select all that apply. Which of the following are typical hydrologic or geomorphic features of arid regions?\n'+'\n'.join(options)+'\nEnter all selected letters.'
    fixes.append({'label':k,'reason':'Preserve all options and accept every ordering of the three keyed selections.'})
   else:
    if n in (27,37) and not r['choices']:
     r['choices']={27:['12 m³/s','14.4 m³/s','18 m³/s','22.5 m³/s'],37:['250 mm','290 mm','330 mm','1,450 mm']}[n]
     fixes.append({'label':k,'reason':'Restore the four printed multiple-choice options; the vision pass had converted this item to numeric.'})
    assert len(r['choices'])==4,(k,r['choices'])
    original=r.get('correct_index');r.update(question_type='single_choice',correct_index=(ord(chosen)-(ord('A')if n%2 else ord('E'))),reference_answer='',accepted=[])
    r['choices']=[chr((ord('A')if n%2 else ord('E'))+i)+'. '+c for i,c in enumerate(r['choices'])]
    if original!=r['correct_index']:fixes.append({'label':k,'reason':'Aligned index with printed alternating A–D / E–H option labels.','extracted':original,'verified':r['correct_index']})
  else:
   key=overlay['written'][k];criteria=key.get('criteria');reference=key.get('reference')or' '.join(criteria)
   r.update(question_type='short_answer',choices=[],correct_index=None,points=key['points'],reference_answer=reference,accepted=[],acceptance_notes=key.get('rubric')or'One point per independent criterion. Accept scientifically equivalent wording. '+' '.join(criteria))
   if criteria:r['rubric_criteria']=criteria
   if key.get('source_key_note'):fixes.append({'label':k,'reason':key['source_key_note']})
  if n>50:
   prompt=prompts[k];assert prompt['points']==r['points'];r['source_context']=prompt['context'];r['stem']=k+'. '+prompt['context']+'\n\n'+prompt['body']
  r['subtopic']=next(t for t,ns in TOPICS.items()if n in ns)
  r['key_evidence']='Owner-provided key PDF, question '+k+'; source comparison retained in key-overlay.json'
  r['has_key_source']=True
  # Extraction holds stay visible and are never silently waived.
  assert not r.get('hold_reasons'),(k,r.get('hold_reasons'))
  r['assets']=[]
  for url in r.get('figures',[]):
   p=ROOT/'app'/url.lstrip('/');b=p.read_bytes();r['assets'].append({'kind':'figure','local_path':str(p.relative_to(ROOT)),'sha256':sha(b),'content_type':'image/jpeg','alt':('Original Hjulström diagram'if n in (50,55) else'Original aquifer cross-section with labels A–D'),'attribution':('Oberlin College & Conservatory, Sediment Transport (February 16, 2004), reproduced in the owner-provided UT paper.'if n in (50,55) else'USGS Water Science School, Aquifers and wells; labels reproduced from the owner-provided UT paper.')})
  if n in (50,55,59):assert r['assets'],('Missing source diagram',k)
  elif r['assets']:raise ValueError(('Unexpected figure pairing',k))
 ordered=sorted(by.values(),key=lambda r:(r['source_number'],r['label']))
 assert len(ordered)==89 and sum(r['points']for r in ordered)==115
 manifest={'title':'Dynamic Planet B/C — UT Invitational, November 2026','duration_minutes':50,'total_points':115,'printed_questions':60,'answer_fields':89,'source_division':'B/C','target_division':'B','source_sha256':sha((PDF_DIR/'[EXAM] 2026 UT Invitational Dynamic Planet.pdf').read_bytes()),'key_sha256':sha((PDF_DIR/'[KEY] 2026 UT Invitational Dynamic Planet.pdf').read_bytes()),'point_discrepancy':overlay['point_discrepancy'],'corrections':fixes,'items':ordered}
 (FOLDER/'exam.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False));return manifest

def store_assets(manifest):
 from google.cloud import storage
 from google.api_core.exceptions import PreconditionFailed
 bucket=storage.Client(project='video-agent-493605').bucket('soplat-artifacts-video-agent-493605')
 keys={}
 for a in [a for r in manifest['items']for a in r['assets']]:
  if a['sha256']in keys:continue
  key='exam-assets/ut-dynamic-planet-2026/'+a['sha256']+'.jpg';raw=(ROOT/a['local_path']).read_bytes();assert sha(raw)==a['sha256']
  try:bucket.blob(key).upload_from_string(raw,content_type=a['content_type'],if_generation_match=0)
  except PreconditionFailed:pass
  assert sha(bucket.blob(key).download_as_bytes())==a['sha256'];keys[a['sha256']]=key
 for p in PDF_DIR.glob('*.pdf'):
  b=p.read_bytes();key='source-papers/ut-dynamic-planet-2026/'+sha(b)+'.pdf'
  try:bucket.blob(key).upload_from_string(b,content_type='application/pdf',if_generation_match=0)
  except PreconditionFailed:pass
 return keys

def build(db,event,m,keys=None):
 existing=[e for e in db.scalars(select(Exam).where(Exam.event_id==event.id))if(e.blueprint or{}).get('ut2026_source_sha256')==m['source_sha256']and not(e.blueprint or{}).get('retired')]
 if existing:return existing[0],False
 sources=[]
 for title,digest in [(m['title'],m['source_sha256']),(m['title']+' — official key',m['key_sha256'])]:
  source=db.scalar(select(Source).where(Source.url=='vision-import://'+digest))
  if not source:source=Source(url='vision-import://'+digest,title=title,publisher='UT Invitational / owner-provided');db.add(source);db.flush()
  sources.append(source)
 rows=copy.deepcopy(m['items'])
 for r in rows:
  r['figures']=[{**{k:v for k,v in a.items()if k!='local_path'},**({'storage_key':keys[a['sha256']]}if keys else{'url':'/static/'+a['local_path'].split('app/static/',1)[1]})}for a in r['assets']]
  r['image_dependent']=bool(r['figures']);r['figure_match']='label_matched'if r['figures']else'none'
 questions=build_questions(db,event,sources[0],sources[1],rows,include_image_dependent=True)
 assert len(questions)==89
 for q,r in zip(questions,rows):
  assert is_gradeable(q.question_type,q.answer_spec),(r['label'],q.answer_spec)
  if r.get('rubric_criteria'):q.answer_spec={**q.answer_spec,'rubric_criteria':r['rubric_criteria']}
  if r['source_number']in(50,55):q.answer_spec={**q.answer_spec,'grading_context':{'source_page':11,'figure':'Original Hjulström diagram; x-axis particle size 0.001–500 mm; y-axis velocity 0.1–500 cm/s. At 30 cm/s: 0.005 mm transport region; 0.3 mm erosion region; 20 mm deposition region. A 1200 mm boulder is outside the horizontal range; no exact threshold can be read.'}}
  elif r['source_number']==59:q.answer_spec={**q.answer_spec,'grading_context':{'source_page':13,'figure':'A: flowing artesian well tapping the confined aquifer. B: dashed potentiometric surface for the confined aquifer. C: brown low-permeability confining layer over the confined aquifer. D: ordinary well in the unconfined aquifer, equilibrated with its water table.'}}
  q.generation_provenance={**q.generation_provenance,'subtopic':r['subtopic'],'source_division':'B/C','ut2026_source_sha256':m['source_sha256'],'source_key_note':next((x['reason']for x in m['corrections']if x['label']==r['label']),None)}
 ex=build_exam(db,event,sources[0],questions,'after_submit',title=m['title'],duration_minutes=50);ex.published=False
 ex.blueprint={**ex.blueprint,'strict_timer':True,'ut2026_source_sha256':m['source_sha256'],'source_division':'B/C','source_date':'2026-11-14','printed_question_count':60,'total_points':115,'point_discrepancy':m['point_discrepancy'],'scoring_overlays':m['corrections'],'topic_review':'Freshwater past paper with original B/C breadth retained; includes an evaporite question, not a claim of exact current Division B syllabus compliance.'}
 for item,r in zip(db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id).order_by(ExamItem.position)),rows):
  item.snapshot={**item.snapshot,'presentation':{'source_label':r['label'],'section':r['section'],'topic':r['subtopic']}}
 assert len(ex.question_ids)==89
 db.flush();return ex,True

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',action='store_true');p.add_argument('--prod',action='store_true');p.add_argument('--apply',action='store_true');p.add_argument('--rollback',type=int);p.add_argument('--db-url',default='sqlite:////tmp/ut-dynamic-planet-2026.db');a=p.parse_args()
 m=prepare()if a.prepare else json.loads((FOLDER/'exam.json').read_text())
 if not a.apply:print(json.dumps({'dry_run':True,'published':False,'title':m['title'],'fields':len(m['items']),'points':sum(r['points']for r in m['items']),'rollback':a.rollback}));return
 assert sha((PDF_DIR/'[EXAM] 2026 UT Invitational Dynamic Planet.pdf').read_bytes())==m['source_sha256'], 'Source exam changed since preparation'
 assert sha((PDF_DIR/'[KEY] 2026 UT Invitational Dynamic Planet.pdf').read_bytes())==m['key_sha256'], 'Source key changed since preparation'
 if a.prod:
  assert os.getenv('SOPLAT_PROD_WRITE')=='1'
  from scripts.release_rm_station_exam import connect
  engine=connect()
 else:
  assert a.db_url.startswith('sqlite:');engine=create_engine(a.db_url);Base.metadata.create_all(engine)
 keys=store_assets(m)if a.prod and not a.rollback else None
 with Session(engine)as db:
  if a.rollback:
   ex=db.get(Exam,a.rollback);assert ex and(ex.blueprint or{}).get('ut2026_source_sha256')==m['source_sha256'];ex.published=False;ex.blueprint={**ex.blueprint,'retired':True,'retired_reason':'UT import rollback; source and student work retained'};created=False
  else:
   event=db.scalar(select(Event).where(Event.slug=='dynamic-planet-b-2027',Event.division=='B',Event.season==2027))
   if not event:
    assert not a.prod;event=Event(slug='dynamic-planet-b-2027',name='Dynamic Planet',division='B',season=2027);db.add(event);db.flush()
   ex,created=build(db,event,m,keys)
  assert not ex.published
  db.add(AuditLog(action='ut_dynamic_planet_import_rollback'if a.rollback else'ut_dynamic_planet_import_unpublished',entity_type='exam',entity_id=str(ex.id),details={'source_sha256':m['source_sha256'],'published':False,'created':created,'answer_fields':89,'points':115}));db.commit()
  result={'exam_id':ex.id,'event_id':ex.event_id,'published':ex.published,'created':created,'rollback':bool(a.rollback),'questions':len(ex.question_ids),'points':115,'strict_timer':True}
 OUT.mkdir(parents=True,exist_ok=True);(OUT/('prod-import.json'if a.prod else'local-import.json')).write_text(json.dumps(result,indent=2));print(json.dumps(result));engine.dispose()
if __name__=='__main__':main()
