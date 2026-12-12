"""Retained subject-specific review of the existing catalog; no publication or invented approval."""
import argparse,json,os,hashlib,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.model_provider import OpenAICompatibleProvider
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'data/review/academic-expansion-2027'
SYSTEM='''Review a 2027 Science Olympiad Division B curriculum as a rigorous subject coach. The official rules supplied control topic rotation and regional versus State/National restrictions. Examine the actual lesson blocks, not merely titles. Existing material may be wrong, repetitive, missing stimuli, or sourced only to secondary references. Do not rubber-stamp or call anything human-approved. This is an audit, not a publication decision. Identify concrete scientific defects with lesson/block identifiers, missing required subskills, superficial coverage, missing diagrams/data, weak checkpoints, practical-task limits and poor assessment structure. Design a condensed coherent course using 12–18 essential lesson groups (fewer if the subject genuinely needs fewer), including explicit advanced-only groups where appropriate; map every non-video source lesson to a group or a documented reference-only disposition. Preserve saved work and editions. Require actual figures for visual tasks, varied unfamiliar transfer tasks and explicit grading criteria, not definitions alone. Past papers guide format, not syllabus or scientific truth. Existing exam metadata may contain cross-subject copy/paste errors or Division C references. Do not claim to have inspected original PDFs. Cite primary scientific source URLs that would need verification, never fabricate claims of having browsed them. Return JSON with event_slug, verdict, course_findings:[{source_slug,block_index,severity,issue,required_fix}], required_scope_gaps:[{rule,topic,missing_or_weak,teaching_needed,assessment_needed}], proposed_groups:[{slug,title,level,source_slugs,learning_goal,figure_or_dataset_needed,transfer_task}], reference_only:[{source_slug,reason}], exam_findings:[{exam_id,severity,issue,required_fix}], primary_sources_to_verify:[{url,topic}], release_blockers:[str]. Distinguish concrete defects from optional improvements. Do not rewrite hundreds of questions in this audit.'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args()
 for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
  v=dotenv_values(ROOT/'.env').get(k)
  if v:os.environ[k]=v
 from app.core.config import get_settings
 get_settings.cache_clear();provider=OpenAICompatibleProvider()
 plan=json.load(open(FOLDER/'plan.json'));inventory=json.load(open(ROOT/'output/academic-expansion-2026-11-29/inventory.json'))
 targets=[r for r in plan['priority_events']if r['status']not in ['previously_optimized','completed_live']and(not a.only or a.only in r['event_slug'])]
 out=FOLDER/'subject-audits';out.mkdir(exist_ok=True)
 def run(row):
  e=next(e for e in inventory if e['id']==row['event_id']);payload={'event_slug':e['slug'],'rules':(ROOT/row['rules_path']).read_text(),'lessons':[{'slug':l['slug'],'title':l['title'],'blocks':l['blocks'],'source_urls':sorted({c['url']for c in l['citations']if c.get('url')})}for l in e['lessons']],'exams':[{'id':ex['id'],'title':ex['title'],'blueprint':ex['blueprint'],'question_count':len(ex['items']),'questions':ex['items']if ex['blueprint'].get('import_kind')=='authored_season_exam'else[{'stem':q['stem'],'question_type':q['question_type']}for q in ex['items'][:4]]}for ex in e['exams']]}
  sha=hashlib.sha256(json.dumps([SYSTEM,payload],sort_keys=True).encode()).hexdigest();path=out/(e['slug']+'.json')
  if path.exists():
   old=json.load(open(path))
   if old.get('input_sha256')==sha and old.get('audit'):return e['slug'],old
  (out/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n')
  for attempt in range(3):
   try:r=provider.generate_json(SYSTEM,json.dumps(payload,ensure_ascii=False)).payload;break
   except Exception:
    if attempt==2:raise
    time.sleep(2)
  assert r.get('event_slug')==e['slug']and r.get('proposed_groups')and r.get('release_blockers')is not None
  result={'input_sha256':sha,'automated_review_only':True,'model':provider.model,'audit':r};path.write_text(json.dumps(result,indent=2)+'\n');return e['slug'],result
 with ThreadPoolExecutor(max_workers=3)as pool:
  jobs={pool.submit(run,t):t for t in targets}
  for f in as_completed(jobs):
   row=jobs[f]
   try:slug,r=f.result();print(json.dumps({'slug':slug,'groups':len(r['audit']['proposed_groups']),'findings':len(r['audit']['course_findings']),'blockers':r['audit']['release_blockers']}),flush=True)
   except Exception as exc:print(json.dumps({'slug':row['event_slug'],'error':str(exc)[:350]}),flush=True)
if __name__=='__main__':main()
