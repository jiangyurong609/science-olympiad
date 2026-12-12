"""Prioritize 2027 Division B course/exam work without changing live offerings."""
import json,re
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
TARGETS=['meteorology','anatomy-and-physiology','heredity','disease-detectives','solar-system','water-quality','remote-sensing','botany','circuit-lab','crime-busters','food-science','codebusters','rocks-and-minerals','dynamic-planet']
DEFERRED={'thermodynamics':'Prebuilt heat-collection device is integral; defer under the owner’s current no-build focus. Its written theory can be a later separate module.', 'experimental-design':'On-site experiment and report, not a conventional exam; defer this performance format.', 'write-it-do-it':'Partner communication and construction task; defer this performance format.'}
BUILD={'boomilever','elastic-launched-glider','elastic-launch-glider','hovercraft','ping-pong-parachute','roller-coaster','scrambler'}

def main():
 inventory=json.loads((ROOT/'output/academic-expansion-2026-11-29/inventory.json').read_text())
 scope=json.loads((ROOT/'docs/season_2027/division_b_scope.json').read_text())['events']
 rows=[]
 live_path=ROOT/'output/meteorology-2026-11-29/production-verification.json'
 live=json.loads(live_path.read_text())if live_path.exists()else{}
 for slug in TARGETS:
  e=next(e for e in inventory if e['slug']==slug+'-b-2027')
  rule=next(r for r in scope if re.sub(r'[^a-z0-9]+','-',r['event'].lower().replace('&','and')).strip('-')==slug)
  n=sum(len(x['items'])for x in e['exams']);visual=sum(bool(i.get('assets')or i.get('presentation',{}).get('table'))for x in e['exams']for i in x['items'])
  rows.append({'event_id':e['id'],'event_slug':e['slug'],'name':e['name'],'official_event_type':rule['event_type'],'focus':rule['topic_focus'],'rules_path':f'docs/season_2027/manual_scope/{slug}.md','official_topic_count':len(rule['topics']),'published_lessons':len(e['lessons']),'published_exams':len(e['exams']),'displayed_asset_or_structured_table_items':visual,'served_items':n,'measurement_limit':'Counts exclude data embedded only in prose. They measure delivery format, not scientific correctness or full rule compliance.','priority':TARGETS.index(slug)+1,'status':'previously_optimized' if slug in ['rocks-and-minerals','dynamic-planet']else 'first_rollout' if slug=='meteorology'else 'queued_for_subject_specific_review','checks_required':['Exact 2027 Division B scope and level restrictions','Condensed core plus retained student work','Current-topic original papers; original PDFs for format only','Real displayed evidence, not named missing diagrams','Independent quantitative keys and actual partial-credit grading','Strict server deadline; one-at-a-time publication and rollback','Bounded teacher topic evidence, coverage and targeted assignments','Actual student and teacher browser checks: correct subject labels, live images, saved work and clear navigation']})
 if len(live.get('live_new_exams',[]))==2 and live.get('core_matches_review'):
  row=next(r for r in rows if r['event_slug']=='meteorology-b-2027');row.update(status='completed_live',published_lessons=live['core_lessons'],rollout={'course_version':live['course_version'],'new_exam_ids':[e['exam_id']for e in live['live_new_exams']],'regional_papers':2,'questions_per_paper':50,'points_per_paper':100,'strict_minutes':50,'data_interpretation_share':.7,'teacher_topic_groups':14,'historical_exam_audit_complete':False})
 report={'season':2027,'division':'B','verified_against':'https://www.soinc.org/events/2027-division-b-events','priority_events':rows,'excluded_from_new_authoring':sorted(BUILD),'deferred':DEFERRED,'trial_events':'Code Craze, Hydraulics and Protein Builders are outside this official-event rollout.','preservation':'Existing build/performance courses are retained. This plan does not unpublish them.','human_sme_approval':False,'status':'Subject-by-subject rollout; inventory is not certification.'}
 (ROOT/'data/review/academic-expansion-2027').mkdir(exist_ok=True)
 (ROOT/'data/review/academic-expansion-2027/plan.json').write_text(json.dumps(report,indent=2)+'\n')
 lines=['# 2027 academic-event expansion','', 'Scope: Division B. Prioritize the 14 official events with conventional knowledge or substantial written/data interpretation practice. Preserve existing offerings; do not manufacture online equivalents of construction or live laboratory work.','', '| Event | Current lessons | Published exams | Next action |','|---|---:|---:|---|']
 lines += [f"| {r['name']} | {r['published_lessons']} | {r['published_exams']} | {r['status'].replace('_',' ')} |"for r in rows]
 lines+=['','Circuit Lab, Crime Busters, Food Science and Water Quality include practical work: the online course/exam must explicitly teach preparation without claiming to reproduce the physical task. Thermodynamics is deferred because it requires a prebuilt device; its written theory is a possible later module. Experimental Design and Write It Do It require a different performance-assessment workflow. Build events and trial events are outside this rollout.','','Each subject must pass its own official-scope, scientific, displayed-evidence and grading review. Inventory counts do not establish difficulty or completeness. Current rotations differ: Meteorology severe storms; Anatomy respiratory/digestive/immune; Water Quality marine/estuaries; Dynamic Planet freshwater. Do not reuse past-season content because an event name matches.','','First completed rollout: Meteorology course, two regional written papers, clear advanced-only material and teacher topic guidance. The Meteorology exam total includes retained historical papers; only the two new regional papers were revised in this rollout. Remaining subjects are queued; they are not described as completed.']
 (ROOT/'docs/season_2027/academic-expansion.md').write_text('\n'.join(lines)+'\n')
 print(f"Priority academic events: {len(rows)}. First rollout: Meteorology. No production writes.")

if __name__=='__main__':main()
