"""Load original source-reviewed papers unpublished, without claiming computed keys."""
import copy
from sqlalchemy import select
from app.models.entities import AuditLog,Exam,ExamItem,Question,QuestionStatus,Source
from app.services.academic_assessment_evidence import IMPORT_KIND,protocol_for,digest,question_snapshot,item_has_source_reviewed_key
from app.services.meteorology_exam_loader import spec_sha256,find_existing,served_assets,retire_test
from app.services.student_visibility import classify_exam

def answer_spec(item):
 base={'points':item['points']}
 if item['question_type']=='single_choice':return{**base,'correct_index':item['correct_index']}
 if item['question_type']=='numeric':return{**base,'answer':item['answer'],'tolerance':item['tolerance']}
 return{**base,'answer':item['answer'],'accepted':item.get('accepted',[]),'rubric':item['rubric'],'rubric_criteria':item['rubric_criteria'],'grading_context':item['grading_context'],'exact_full_credit':False}

def figure_presentation(item, scenario, items):
 """A topic cluster may contain a schematic and a separate tissue photograph."""
 hashes={a['sha256']for a in item.get('assets',[])}
 if not hashes:return {'figure_no':None,'cluster_positions':[]}
 matching=[i['position']for i in items if i['scenario']==item['scenario']and {a['sha256']for a in i.get('assets',[])}==hashes]
 return {'figure_no':None if item.get('micrograph_key')else scenario['figure_no'],'cluster_positions':matching}

def load_test(db,event,test,meta):
 from app.services.scientific_text import ensure_readable
 ensure_readable([test['instructions'],*[{k:i[k]for k in ['stem','choices','answer','explanation','rubric_criteria']}for i in test['items']]])
 protocol=protocol_for(event.slug)
 if not protocol or event.season!=2027 or event.division!='B':raise ValueError('No reviewed protocol for this event')
 if event.slug in {'heredity-b-2027','disease-detectives-b-2027','solar-system-b-2027','botany-b-2027','circuit-lab-b-2027'}:
  from app.services.academic_coaching import labels_for
  labels=labels_for(event.slug)
  if any(i.get('topic')not in labels or i.get('coaching_topic',i.get('topic'))not in labels for i in test['items']):raise ValueError('Unrecognized subject teaching topic')
 if event.slug=='water-quality-b-2027':
  from app.services.academic_coaching import labels_for
  labels=labels_for(event.slug)
  if any(i.get('coaching_topic',i.get('topic'))not in labels or i.get('topic')not in {*labels,'water_reef_identification'}for i in test['items']):raise ValueError('Unrecognized water-quality teaching topic')
 if event.slug=='remote-sensing-b-2027':
  from app.services.academic_coaching import labels_for
  if any(i.get('coaching_topic')not in labels_for(event.slug)or i.get('topic')not in {'remote_concepts','remote_data_analysis'}for i in test['items']):raise ValueError('Unrecognized remote-sensing teaching topic')
 sha=spec_sha256(test)
 if meta.get('reviewed_spec_sha256')!=sha:raise ValueError('Review does not describe this exact paper')
 evidence=meta.get('item_evidence')or{}
 if set(map(int,evidence))!={i['position']for i in test['items']}:raise ValueError('Incomplete per-item review evidence')
 existing=[e for e in find_existing(db,event,test['test_id'])if not(e.blueprint or{}).get('retired')]
 matching=[e for e in existing if e.blueprint['generated_original'].get('spec_sha256')==sha]
 if matching:return{'action':'skipped_exists','exam_ids':[e.id for e in matching]}
 if existing:raise ValueError('Retire the older test explicitly before replacement; retain its work')
 url='generated-original://'+test['test_id'];source=db.scalar(select(Source).where(Source.url==url))
 if not source:source=Source(url=url,title=test['title'],publisher='generated-original');db.add(source);db.flush()
 scenes={s['scenario']:s for s in test['scenarios']};questions=[]
 for i in sorted(test['items'],key=lambda x:x['position']):
  sc=scenes[i['scenario']];proof=copy.deepcopy(evidence.get(i['position'],evidence.get(str(i['position']))))
  if proof.get('protocol',protocol)!=protocol:raise ValueError('Independent evidence uses another subject protocol')
  if event.slug in {'heredity-b-2027','disease-detectives-b-2027','solar-system-b-2027','water-quality-b-2027','remote-sensing-b-2027','botany-b-2027','circuit-lab-b-2027'}and proof.get('protocol')!=protocol:raise ValueError('Missing subject review protocol')
  q=Question(event_id=event.id,source_id=source.id,status=QuestionStatus.MACHINE_VALIDATED.value,question_type=i['question_type'],stem=i['stem'],choices=i['choices'],assets=served_assets(i,meta),answer_spec=answer_spec(i),explanation=i['explanation'],citations=[{'source_id':source.id},{'url':i['science_source'],'title':'Scientific background'}],difficulty={'easy':.3,'medium':.5,'hard':.7}[i['tier']],cognitive_level='application'if i['data_interpretation']else'analysis'if i['tier']=='hard'else'recall',estimated_seconds=i['estimated_seconds'],generation_provenance={'import_kind':IMPORT_KIND,'original':True,'generator_version':meta['generator_version'],'test_id':test['test_id'],'spec_sha256':sha,'event_slug':event.slug,'section':i['section'],'subtopic':i['topic'],'topic':i['topic'],'topic_tags':[i['topic'],i['kind'],i['tier']],'scenario':i['scenario'],'figure_no':sc['figure_no'],'cluster_positions':sc['items'],'tiebreaker':i['tiebreaker'],'label':str(i['position']),'source_review_protocol':protocol,'image_dependent':bool(i['assets']),'figure_resolved':bool(i['assets'])})
  # Preserve visible author/credit and licence links, including agency-policy
  # images and CC BY-SA images. Scientific reading links belong in post-exam
  # citations. Attribution links are separate from those; internal paths are private.
  q.assets=[{k:v for k,v in a.items()if k not in {'file','source_url'}}for a in q.assets]
  q.generation_provenance={**q.generation_provenance,**figure_presentation(i,sc,test['items'])}
  q.citations=[{'source_id':source.id},*[{'url':url,'title':'Scientific background'}for url in i.get('science_sources',[i['science_source']])]]
  db.add(q);db.flush()
  if event.slug=='anatomy-and-physiology-b-2027':
   from app.services.anatomy_coaching import assessment_topic
   coaching_topic=assessment_topic(test['test_id'],i['position'],i['topic'])
   annotation_revision='anatomy-teaching-20261130'
  else:
   coaching_topic=i.get('coaching_topic',i['topic']);annotation_revision=event.slug+'-teaching-20261130'
  q.generation_provenance={**q.generation_provenance,
   'coaching_subtopic':coaching_topic,
   'teaching_topic_annotation':{'question_version':q.version,'revision':annotation_revision,'method':'Curated assessed mechanism and matching course destination; not scientific key approval'}}
  snapshot=question_snapshot(q)
  proof.update(protocol=protocol,reviewed_version=q.version,reviewed_event_id=event.id,content_sha256=digest(snapshot))
  q.validation_report={'source_reviewed_practice':proof}
  # Exercise the exact runtime gate before an immutable row can be served.
  from types import SimpleNamespace
  if not item_has_source_reviewed_key(q,SimpleNamespace(question_version=q.version,snapshot=snapshot),expected_event_id=event.id):raise ValueError('Independent evidence failed for position '+str(i['position']))
  questions.append(q)
 exam=Exam(event_id=event.id,title=test['title'],duration_minutes=test['duration_minutes'],question_ids=[q.id for q in questions],published=False,release_class='machine_practice',blueprint={'instructions':test.get('instructions',''),'import_kind':IMPORT_KIND,'strict_timer':True,'feedback_mode':'after_submit','snapshot_schema':1,'question_count':len(questions),'season_fit':'2027','topic':event.slug,'generated_original':{'test_id':test['test_id'],'spec_sha256':sha,'generator_version':meta['generator_version'],'profile':test['profile'],'original':True,'timing_target':test['timing_target'],'assurance':'Separate blind figure solving and source-grounded automated critique; no human SME approval or empirical difficulty calibration.'}})
 db.add(exam);db.flush()
 for pos,q in enumerate(questions):db.add(ExamItem(exam_id=exam.id,question_id=q.id,question_version=q.version,position=pos,snapshot=question_snapshot(q)))
 db.flush();exam.disposition=classify_exam(db,exam)
 db.add(AuditLog(action='source_reviewed_academic_exam_created_unpublished',entity_type='exam',entity_id=str(exam.id),details={'test_id':test['test_id'],'spec_sha256':sha,'items':len(questions),'protocol':protocol,'review_manifest_sha256':digest(evidence)}))
 return{'action':'created_unpublished','exam_id':exam.id,'items':len(questions),'points':sum(i['points']for i in test['items']),'published':False,'disposition':exam.disposition}
