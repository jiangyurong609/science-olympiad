"""Exact-content evidence for labelled, automatically reviewed academic practice.

This path does not assert deterministic derivation or human approval. It requires
separate blind solving and source-grounded image critique bound to the served
snapshot. Missing, stale, or disagreeing evidence refuses new exposure.
"""
import hashlib,json,math
from app.services.scoring import is_gradeable

IMPORT_KIND='source_reviewed_original_academic'
PROTOCOL='anatomy-blind-source-image-review-v3'
REVIEW_PROTOCOLS={
 'anatomy-and-physiology-b-2027':PROTOCOL,
 'heredity-b-2027':'heredity-blind-source-image-review-v1',
 'disease-detectives-b-2027':'disease-blind-source-image-review-v1',
 'solar-system-b-2027':'solar-blind-source-image-review-v1',
 'water-quality-b-2027':'water-quality-blind-source-image-review-v1',
 'remote-sensing-b-2027':'remote-sensing-blind-source-image-review-v1',
 'botany-b-2027':'botany-blind-source-image-review-v1',
 'circuit-lab-b-2027':'circuit-lab-blind-source-image-review-v1',
}

def protocol_for(event_slug):
 return REVIEW_PROTOCOLS.get(event_slug)

def digest(value):
 return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def question_snapshot(q):
 p=q.generation_provenance or{}
 return {'stem':q.stem,'choices':q.choices,'assets':q.assets,'question_type':q.question_type,
  'presentation':{'section':p.get('section',''),'topic':p.get('subtopic',''),'figure_no':p.get('figure_no'),'cluster_positions':p.get('cluster_positions',[]),'tiebreaker':p.get('tiebreaker',False),**({'context':p['presentation_context']}if p.get('presentation_context')else{})},
  'answer_spec':q.answer_spec,'explanation':q.explanation,'citations':q.citations,'concept_id':q.concept_id,'estimated_seconds':q.estimated_seconds}

def item_has_source_reviewed_key(q,item,*,expected_event_id=None):
 p=q.generation_provenance or{};r=(q.validation_report or{}).get('source_reviewed_practice')or{}
 if p.get('import_kind')!=IMPORT_KIND or p.get('original')is not True:return False
 # Each subject has an explicitly registered independent review protocol.
 protocol=protocol_for(p.get('event_slug'))
 if not protocol or r.get('protocol')!=protocol:return False
 if p.get('event_slug')in {'heredity-b-2027','disease-detectives-b-2027','solar-system-b-2027','botany-b-2027','circuit-lab-b-2027'}:
  from app.services.academic_coaching import labels_for
  labels=labels_for(p['event_slug'])
  if p.get('subtopic')not in labels or p.get('coaching_subtopic',p.get('subtopic'))not in labels:return False
 if p.get('event_slug')=='water-quality-b-2027':
  from app.services.academic_coaching import labels_for
  labels=labels_for(p['event_slug'])
  if p.get('coaching_subtopic')not in labels:return False
  if p.get('subtopic')not in labels and p.get('subtopic')!='water_reef_identification':return False
 if p.get('event_slug')=='remote-sensing-b-2027':
  from app.services.academic_coaching import labels_for
  if p.get('coaching_subtopic')not in labels_for(p['event_slug']):return False
  if p.get('subtopic')not in {'remote_concepts','remote_data_analysis'}:return False
 if r.get('reviewed_event_id')!=q.event_id or(expected_event_id is not None and q.event_id!=expected_event_id):return False
 if q.status!='machine_validated' or r.get('passed')is not True:return False
 if not p.get('spec_sha256')or not r.get('input_sha256'):return False
 if item.question_version!=q.version or r.get('reviewed_version')!=q.version:return False
 current=question_snapshot(q)
 if digest(current)!=r.get('content_sha256')or item.snapshot!=current:return False
 if not is_gradeable(q.question_type,q.answer_spec or{}):return False
 try:
  points=float(q.answer_spec.get('points',0))
  if not math.isfinite(points)or points<=0:return False
 except (TypeError,ValueError):return False
 blind=r.get('independent_solver')or{};verify=r.get('independent_verifier')or{}
 if blind.get('ambiguous')is not False or not blind.get('answer')or not blind.get('reasoning'):return False
 if verify.get('passed')is not True or verify.get('errors'):return False
 if not all(verify.get(k)is True for k in['blind_agrees','grounding_supported','rubric_sound']):return False
 sources=r.get('source_support')or[];urls={s.get('url')for s in sources if s.get('sha256')and s.get('title')}
 if not urls or urls!={c['url']for c in(q.citations or[])if c.get('url')}:return False
 if q.question_type=='single_choice':
  key=q.answer_spec.get('correct_index')
  return isinstance(key,int)and not isinstance(key,bool)and 0<=key<len(q.choices)and blind.get('correct_index')==key
 if q.question_type=='numeric':
  try:
   a=float(blind['numeric_answer']);b=float(q.answer_spec['answer']);t=float(q.answer_spec['tolerance'])
   return all(math.isfinite(n)for n in[a,b,t])and t>=0 and abs(a-b)<=t
  except (KeyError,TypeError,ValueError):return False
 try:
  points=float(q.answer_spec.get('points',0))
  return q.question_type=='short_answer'and math.isfinite(points)and points>0 and len(q.answer_spec.get('rubric_criteria',[]))==points
 except (TypeError,ValueError):return False
