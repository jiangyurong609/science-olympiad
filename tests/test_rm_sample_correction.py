"""Correct the sulfur key in a new edition and retain historic questions/work."""
import json
from copy import deepcopy
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event,Exam,ExamItem,Question,Source
from scripts.repair_rm_sample_labels import ROOT,national,rollback,labels,rollback_labels,LABELS,tag_national,rollback_topics

def test_national_correction_is_immutable_and_rollback_restores_source(client):
    snapshots=[{'stem':f'Study question {n}','question_type':'single_choice','choices':['A','B','C','D'],'assets':[],'answer_spec':{'correct_index':3,'points':1 if n==13 or 71<=n<=78 else 2}} for n in range(1,80)]
    baseline={'blueprint':{'pack':'Synthetic study pack','strict_timer':True},'items':[{'snapshot':s} for s in snapshots]}
    with SessionLocal() as db:
        db.add(Event(id=61,slug='sample-rocks',name='Rocks',division='B',season=2027));sid=1;db.add(Source(id=sid,title='Retained study pack',url='https://example.com/pack'));db.flush()
        qs=[]
        for item in baseline['items']:
            s=item['snapshot'];q=Question(event_id=61,source_id=sid,status='draft',stem=s['stem'],question_type=s['question_type'],choices=s.get('choices',[]),assets=s.get('assets',[]),answer_spec=s['answer_spec'],generation_provenance={'import_kind':'study_pack'})
            db.add(q);db.flush();qs.append(q)
        old=Exam(id=418,event_id=61,title='Old sample',duration_minutes=50,question_ids=[q.id for q in qs],published=True,disposition='imported_practice',release_class='study_pack_practice',blueprint=deepcopy(baseline['blueprint']))
        db.add(old);db.flush()
        for pos,(q,item) in enumerate(zip(qs,baseline['items'])):db.add(ExamItem(exam_id=418,question_id=q.id,position=pos,snapshot=deepcopy(item['snapshot'])))
        db.flush();old_key=deepcopy(qs[12].answer_spec);result=national(db,audited_snapshots=snapshots);db.flush()
        assert not old.published
        new=db.get(Exam,result['exam_id']);assert new.published and new.release_class=='study_pack_practice'
        item=db.scalars(select(ExamItem).where(ExamItem.exam_id==new.id,ExamItem.position==12)).one()
        assert item.snapshot['answer_spec']['correct_index']==0 and item.snapshot['choices'][0]=='A yellow, odorless, nonmetallic solid'
        assert item.question_id!=qs[12].id and qs[12].answer_spec==old_key
        for q in db.scalars(select(Question).where(Question.id.in_(new.question_ids))):assert q.generation_provenance.get('topic_tags')
        before=deepcopy(db.get(Question,new.question_ids[0]).generation_provenance);tag_national(db,new.id);db.flush();rollback_topics(db,new.id);db.flush();assert db.get(Question,new.question_ids[0]).generation_provenance==before
        rollback(db,new.id);db.flush();assert old.published and not new.published and qs[12].answer_spec==old_key

def test_each_label_change_has_a_working_audited_rollback(client):
    with SessionLocal() as db:
        db.add(Event(id=61,slug='labels-rocks',name='Rocks',division='B',season=2027));db.flush()
        for eid in LABELS:db.add(Exam(id=eid,event_id=61,title=f'Original {eid}',blueprint={'retained':eid},published=True))
        db.flush();changed=labels(db);db.flush();assert len(changed)==len(LABELS)
        for eid in LABELS:
            rollback_labels(db,eid);db.flush();e=db.get(Exam,eid);assert e.title==f'Original {eid}' and e.blueprint=={'retained':eid,'strict_timer':True} and e.published
