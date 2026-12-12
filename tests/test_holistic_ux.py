"""Read-only review evidence can be loaded on demand without changing a review gate."""
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event, Lesson, LessonVersion, Source, SourceSnapshot, SourcePassage


def test_compact_review_queue_retains_exact_version_evidence(client, admin_token, student_token):
    with SessionLocal() as db:
        event=Event(slug='ux-evidence',name='Rocks',division='B',season=2027)
        source=Source(title='Retained reference',url='https://example.com/reference')
        db.add_all([event,source]);db.flush()
        snapshot=SourceSnapshot(source_id=source.id,final_url=source.url,content_hash='a'*64,extracted_text='Scratch resistance. '*20000)
        db.add(snapshot);db.flush()
        passage=SourcePassage(source_id=source.id,source_snapshot_id=snapshot.id,locator='Page 2',text=snapshot.extracted_text,content_hash='b'*64)
        db.add(passage);db.flush()
        lesson=Lesson(event_id=event.id,slug='scratch',title='Scratch test',current_version=1)
        db.add(lesson);db.flush()
        citation={'source_id':source.id,'source_snapshot_id':snapshot.id,'source_passage_id':passage.id}
        db.add_all([LessonVersion(lesson_id=lesson.id,version=1,content=[],citations=[citation]),LessonVersion(lesson_id=lesson.id,version=2,content=[],citations=[])])
        db.commit();lid=lesson.id
    headers={'Authorization':f'Bearer {admin_token}'}
    full=client.get('/api/content/lessons/review-queue',headers=headers)
    compact=client.get('/api/content/lessons/review-queue?compact=true',headers=headers)
    assert full.status_code==compact.status_code==200
    old=next(row for row in full.json() if row['id']==lid and row['version']==1)
    thin=next(row for row in compact.json() if row['id']==lid and row['version']==1)
    assert old['next_stage']==thin['next_stage']=='editor'
    assert thin['evidence_loaded'] is False and 'text' not in thin['evidence'][0]
    assert len(compact.content)<len(full.content)/20
    evidence=client.get(f'/api/content/lessons/{lid}/review-evidence?version=1',headers=headers)
    assert evidence.status_code==200 and evidence.json()['evidence']==old['evidence']
    assert client.get(f'/api/content/lessons/{lid}/review-evidence?version=2',headers=headers).json()['evidence']==[]
    assert client.get(f'/api/content/lessons/{lid}/review-evidence?version=99',headers=headers).status_code==404
    assert client.get(f'/api/content/lessons/{lid}/review-evidence?version=1',headers={'Authorization':f'Bearer {student_token}'}).status_code==403
    with SessionLocal() as db:
        assert db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==lid,LessonVersion.version==1)).review_status=='draft'


def test_missing_topic_metadata_is_not_a_student_weakness():
    from app.services.teaching_insights import topic_rows
    rows=[{'topic':'Topic not recorded','state':'incorrect','earned':0,'possible':2,'seconds':4} for _ in range(4)]
    row=topic_rows(rows)[0]
    assert row['assessment']=='unmapped'
    assert row['graded']==4 and row['score_pct']==0
    assert 'cannot identify' in row['guidance']
