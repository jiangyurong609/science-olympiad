"""Relabel concept/historical papers and publish one immutable sulfur correction. Dry-run default."""
import argparse,copy,json,os,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import AuditLog,Exam,ExamItem,Question,Source,SourceSnapshot
from app.services.past_test_import import build_exam
from app.services.scoring import is_gradeable,score_response
from app.services.student_visibility import can_start_new_attempt
from scripts.release_rm_station_exam import connect
from scripts.release_rm_audit_repairs import live_assets,digest,assert_retirement_safe
SULFUR_CORRECTION = {'stem': 'Which statement correctly describes pure elemental sulfur at room temperature?', 'choices': ['A yellow, odorless, nonmetallic solid', 'A strongly magnetic metallic solid', 'A colorless gas with a rotten-egg odor', 'A mineral that always fizzes vigorously in cold dilute acid'], 'assets': [], 'question_type': 'single_choice', 'answer_spec': {'correct_index': 0, 'points': 1.0, 'distractor_error_types': {}}, 'explanation': 'Pure elemental sulfur is a yellow, odorless, nonmetallic solid. The familiar rotten-egg odor is associated with hydrogen sulfide, not an intrinsic odor of pure sulfur.', 'citations': [{'url': 'https://pubchem.ncbi.nlm.nih.gov/element/S'}, {'url': 'https://www.cdc.gov/niosh/npg/npgd0337.html'}], 'concept_id': None, 'estimated_seconds': 60}
ROOT=Path.cwd();ACTION='rm_sample_label_correction_20261129'
LABELS={416:'Rocks and Minerals: Concept Review — Foundations (Study Pack)',417:'Rocks and Minerals: Concept Review — Mixed Topics (Study Pack)',419:'Rocks and Minerals: Concept Review — Mixed Division Topics (Study Pack)',424:'Rocks and Minerals B: Kraemer 2018 — Historical Practice',425:'Rocks and Minerals B: Rickards 2025–26 — Historical Extract (283 of 296 points)',478:'Rocks and Minerals B: B086 — Corrected Historical Practice (86 questions)'}
TOPIC_GROUPS = {
    'Mineral definition and rock classification':[1,30],
    'Hardness and tenacity':[2,9,29,65],
    'Luster and streak':[3,4,20],
    'Cleavage and fracture':[5,6],
    'Density and specific gravity':[7],
    'Light transmission':[8],
    'Carbonate reaction and properties':[10,61],
    'Fluorescence':[11], 'Magnetism':[12],
    'Elemental sulfur properties':[13], 'Reported sensory properties':[14],
    'Piezoelectricity':[15], 'Mineral habits':[16,17,18,19,60],
    'Trace elements and gem varieties':[21], 'Polymorphism':[22],
    'Mineral groups':[23,24,73], 'Evaporite formation':[25],
    'Chemical and biochemical sedimentary rocks':[26,43,50,62],
    'Igneous mineralogy and composition':[27,36,37], 'Mineral geochronology':[28],
    'Metamorphic textures':[31,54,55,63,66],
    'Igneous textures and cooling':[32,33,34,35,41],
    'Igneous formations and tectonic settings':[38,39,42],
    'Rock and mineral identification':[40,71,77],
    'Clastic sediment mineralogy and grain size':[44,45],
    'Sedimentary structures and environments':[46,48,49,51,52,53,69],
    'Sediment sorting and rounding':[47,64,74],
    'Metamorphic minerals and protoliths':[56,57],
    'Metamorphic processes and grade':[58,59,70,78],
    'Sedimentary textures':[67], 'Rock cycle and tectonic integration':[68,76,79],
    'Mineral diagnostics and resource uses':[72], 'Bowen reaction series':[75],
}
TOPICS={position:[topic] for topic,positions in TOPIC_GROUPS.items() for position in positions}
assert set(TOPICS)==set(range(1,80))

def tag_national(db,eid):
    exam=db.get(Exam,eid);assert exam and exam.blueprint.get('audit_correction',{}).get('parent_exam_id')==418
    items=db.scalars(select(ExamItem).where(ExamItem.exam_id==eid).order_by(ExamItem.position)).all();assert len(items)==79
    questions={q.id:q for q in db.scalars(select(Question).where(Question.id.in_([i.question_id for i in items])))}
    before={}
    for n,item in enumerate(items,1):
        q=questions[item.question_id];before[str(q.id)]=(q.generation_provenance or {}).get('topic_tags');q.generation_provenance={**q.generation_provenance,'topic_tags':TOPICS[n]}
    db.add(AuditLog(action=ACTION+'_topics',entity_type='exam',entity_id=str(eid),details={'before_topic_tags':before,'mapping':'Study-pack positions mapped to their actual scientific topic; content, keys and snapshots unchanged.','rollback':f'SOPLAT_PROD_WRITE=1 .venv/bin/python scripts/repair_rm_sample_labels.py rollback-topics --exam-id {eid} --apply'}))
    return {'exam_id':eid,'questions_tagged':79,'question_content_changed':False}
def rollback_topics(db,eid):
    audit=db.scalars(select(AuditLog).where(AuditLog.action==ACTION+'_topics',AuditLog.entity_id==str(eid)).order_by(AuditLog.id.desc())).first();assert audit
    questions=db.scalars(select(Question).where(Question.id.in_([int(k) for k in audit.details['before_topic_tags']]))).all()
    for q in questions:
        prov=dict(q.generation_provenance);before=audit.details['before_topic_tags'][str(q.id)]
        if before is None:prov.pop('topic_tags',None)
        else:prov['topic_tags']=before
        q.generation_provenance=prov
    db.add(AuditLog(action=ACTION+'_topics_rollback',entity_type='exam',entity_id=str(eid),details={'restored_audit_id':audit.id}));return {'restored_exam_id':eid}

def labels(db):
    result=[]
    for eid,title in LABELS.items():
        e=db.get(Exam,eid)
        if e.title==title:continue
        before={'title':e.title,'blueprint':copy.deepcopy(e.blueprint)}
        e.title=title;e.blueprint={**e.blueprint,'audit_scope_label':'Concept review, not a calibrated full competition simulation' if eid in [416,417,419] else 'Historical practice; check current Division B scope. Not a current-season difficulty calibration.'}
        if eid==425:e.blueprint={**e.blueprint,'source_total_points':296,'served_total_points':283,'extract_note':'This extract serves 283 of the source cover’s 296 points and may include advanced historical topics.'}
        db.add(AuditLog(action=ACTION+'_label',entity_type='exam',entity_id=str(eid),details={'before':before,'after_title':title,'rollback':f'SOPLAT_PROD_WRITE=1 .venv/bin/python scripts/repair_rm_sample_labels.py rollback-labels --exam-id {eid} --apply'}));result.append({'exam_id':eid,'title':title})
    return result

def national(db, *, audited_snapshots=None):
    old=db.get(Exam,418);snapshot=copy.deepcopy(SULFUR_CORRECTION);rows=db.scalars(select(ExamItem).where(ExamItem.exam_id==old.id).order_by(ExamItem.position)).all()
    if audited_snapshots is None:
        baseline=next(e for e in json.load(open(ROOT/'output/rm-mock-audit-2026-11-29/live-exams.json')) if e['id']==418);audited_snapshots=[i['snapshot'] for i in baseline['items']]
    assert digest([r.snapshot for r in rows])==digest(audited_snapshots),'Historical source edition changed'
    assert old.published and len(rows)==79
    assert_retirement_safe(db,old)
    retained=[copy.deepcopy(snapshot if n==13 else row.snapshot) for n,row in enumerate(rows,1)]
    for entry in retained:
        for asset in entry.get('assets',[]):
            if asset.get('url','').startswith('/static/'):
                asset['sha256']=hashlib.sha256((ROOT/'app'/asset['url'].lstrip('/')).read_bytes()).hexdigest()
    source=Source(url='corrected-study-pack://rm-starter-pack-2027/b-national/2026-11-29',title='Rocks & Minerals 2027 Starter Pack — corrected extended-topic sample',publisher='Owner-provided study pack with explicit source-cited correction',content_hash=digest(retained),metadata_json={'import_kind':'study_pack','parent_exam_id':418,'pack':old.blueprint.get('pack'),'corrected_position':13})
    db.add(source);db.flush();db.add(SourceSnapshot(source_id=source.id,final_url=source.url,content_hash=source.content_hash,content_type='application/json',extracted_text='\n\n'.join(s['stem'] for s in retained),metadata_json={'retained_exam_snapshots':True,'parent_exam_id':418,'corrected_position':13}))
    questions=[]
    for n,row in enumerate(rows,1):
        original=db.get(Question,row.question_id);s=copy.deepcopy(retained[n-1]);assert is_gradeable(s['question_type'],s['answer_spec'])
        q=Question(event_id=61,source_id=source.id,status='draft',version=1,stem=s['stem'],question_type=s['question_type'],choices=s.get('choices',[]),assets=s.get('assets',[]),answer_spec=s['answer_spec'],explanation=s.get('explanation',''),citations=s.get('citations',[]),generation_provenance={**original.generation_provenance,'audit_correction':True,'topic_tags':TOPICS[n],'parent_question_id':original.id,'correction_note':'Pure sulfur is odorless; hydrogen sulfide is the rotten-egg-smelling gas.' if n==13 else 'Retained original study-pack item in immutable corrected edition.'})
        db.add(q);db.flush();questions.append(q)
    new=build_exam(db,old.event,source,questions,'after_submit',title='Rocks and Minerals: Concept Review — Extended Topics (Corrected Study Pack)',duration_minutes=50)
    new.release_class='study_pack_practice';new.blueprint={**new.blueprint,'import_kind':'study_pack','strict_timer':True,'audit_scope_label':'Concept review only; not a calibrated National-level simulation.','question_count':79,'total_points':149,'audit_correction':{'parent_exam_id':old.id,'corrected_position':13,'scientific_sources':snapshot['citations']}}
    before={'published':old.published,'blueprint':copy.deepcopy(old.blueprint)}
    audit=AuditLog(action=ACTION+'_national',entity_type='exam',entity_id=str(new.id),details={'before':before,'old_exam_id':old.id,'new_exam_id':new.id,'rollback':f'SOPLAT_PROD_WRITE=1 .venv/bin/python scripts/repair_rm_sample_labels.py rollback --exam-id {new.id} --apply'})
    db.add(audit);db.flush();new.blueprint={**new.blueprint,'audit_correction':{**new.blueprint['audit_correction'],'audit_id':audit.id}}
    old.published=False;old.blueprint={**old.blueprint,'retired':True,'replaced_by_exam_id':new.id,'retired_reason':'Immutable corrected study-pack edition; all original work retained'}
    assert can_start_new_attempt(db,new)[0]
    assert sum(float(q.answer_spec.get('points',1)) for q in questions)==149
    for index in range(4):assert score_response(questions[12],{'selected_index':index})[1]==(1 if index==0 else 0)
    return {'exam_id':new.id,'old_exam_id':old.id,'questions':79,'points':149,'corrected_position':13,'audit_id':audit.id,'rollback':audit.details['rollback']}
def rollback(db,eid):
    e=db.get(Exam,eid);a=db.get(AuditLog,e.blueprint.get('audit_correction',{}).get('audit_id'))
    assert a and a.action==ACTION+'_national';old=db.get(Exam,a.details['old_exam_id']);old.published=a.details['before']['published'];old.blueprint=a.details['before']['blueprint'];e.published=False;e.blueprint={**e.blueprint,'retired':True}
    db.add(AuditLog(action=ACTION+'_rollback',entity_type='exam',entity_id=str(eid),details={'restored_exam_id':old.id}));return {'restored_exam_id':old.id,'retained_unpublished_exam_id':eid}
def rollback_labels(db,eid):
    a=db.scalars(select(AuditLog).where(AuditLog.action==ACTION+'_label',AuditLog.entity_id==str(eid)).order_by(AuditLog.id.desc())).first()
    assert a,'No label audit';e=db.get(Exam,eid);e.title=a.details['before']['title'];e.blueprint=a.details['before']['blueprint']
    db.add(AuditLog(action=ACTION+'_label_rollback',entity_type='exam',entity_id=str(eid),details={'restored_audit_id':a.id}));return {'restored_exam_id':eid}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('command',choices=['labels','national','rollback','rollback-labels','tag-national','rollback-topics']);ap.add_argument('--exam-id',type=int);ap.add_argument('--apply',action='store_true');args=ap.parse_args()
    if not args.apply:print(json.dumps({'dry_run':True,'command':args.command,'titles':LABELS if args.command=='labels' else None}));return
    assert os.environ.get('SOPLAT_PROD_WRITE')=='1'
    if args.command=='national':
        assert os.environ.get('SOPLAT_PROD_EXPOSE')=='1'
        review=json.load(open(ROOT/'data/review/rm-audit-fixes-2026-11-29/sulfur-review.json'))
        proposal=SULFUR_CORRECTION
        assert review.get('input_sha256')==digest(proposal) and review.get('result',{}).get('passed') and not review['result'].get('errors')
        baseline=next(e for e in json.load(open(ROOT/'output/rm-mock-audit-2026-11-29/live-exams.json')) if e['id']==418)
        for item in baseline['items']:
            for asset in item['snapshot'].get('assets',[]):asset['sha256']=hashlib.sha256((ROOT/'app'/asset['url'].lstrip('/')).read_bytes()).hexdigest()
        live_assets(baseline,upload=True)
    engine=connect()
    with Session(engine) as db:
        result=labels(db) if args.command=='labels' else national(db) if args.command=='national' else rollback_labels(db,args.exam_id) if args.command=='rollback-labels' else tag_national(db,args.exam_id) if args.command=='tag-national' else rollback_topics(db,args.exam_id) if args.command=='rollback-topics' else rollback(db,args.exam_id);db.commit()
    engine.dispose();out=ROOT/'output/rm-audit-fixes-2026-11-29';(out/('sample-'+args.command+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
