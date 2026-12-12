"""Publish or unpublish the reviewed UT paper; never alter snapshots or student work.

Dry-run default. Production changes require --apply and SOPLAT_PROD_WRITE=1.
Rollback: same command with --rollback --apply.
"""
import argparse,copy,json,os
from pathlib import Path
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from app.models.entities import Exam,ExamItem,Question,AuditLog
from app.services.scoring import is_gradeable
from app.services.student_visibility import can_start_new_attempt
from scripts.import_ut_dynamic_planet_2026 import FOLDER,OUT,sha
from scripts.release_rm_station_exam import connect

def validate(db,ex,manifest):
    assert ex.id and ex.event_id==58 and not(ex.blueprint or{}).get('retired')
    assert ex.duration_minutes==50 and ex.blueprint.get('strict_timer')
    assert ex.blueprint.get('ut2026_source_sha256')==manifest['source_sha256']
    items=db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id).order_by(ExamItem.position)).all()
    assert len(items)==89 and [i.question_id for i in items]==ex.question_ids
    assert sum(i.snapshot['answer_spec']['points']for i in items)==115
    for i,r in zip(items,manifest['items']):
        s=i.snapshot;spec=s['answer_spec'];q=db.get(Question,i.question_id)
        assert s['stem']==r['stem']and s['choices']==r['choices']and spec['points']==r['points']
        assert is_gradeable(s['question_type'],spec)and q.version==i.question_version
        assert q.generation_provenance.get('subtopic')==r['subtopic']
        assert [a['sha256']for a in s['assets']]==[a['sha256']for a in r['assets']]
        if r['question_type']=='single_choice':assert spec['correct_index']==r['correct_index']
        else:assert spec['answer']==r['reference_answer']
        if r.get('rubric_criteria'):assert spec['rubric_criteria']==r['rubric_criteria']
        if r['source_number']>50:assert r.get('source_context')and r['source_context']in s['stem']
    return items

def verify_images(items):
    import httpx
    from app.core.config import get_settings
    from app.services.media_storage import playback_url
    settings=get_settings();settings.artifact_store_backend='gcs';settings.artifact_store_bucket='soplat-artifacts-video-agent-493605';settings.gcs_signing_service_account='696895430749-compute@developer.gserviceaccount.com'
    assets={a['sha256']:a for i in items for a in i.snapshot['assets']}
    assert len(assets)==2
    for digest,a in assets.items():
        assert a.get('storage_key')and not a.get('url')
        response=httpx.get(playback_url(a['storage_key']),timeout=40);response.raise_for_status()
        assert response.headers.get('content-type','').startswith('image/')and sha(response.content)==digest
    return len(assets)

def change(db,ex,*,published):
    before=ex.published;ex.published=published
    db.add(AuditLog(action='ut_dynamic_planet_published'if published else'ut_dynamic_planet_unpublished',entity_type='exam',entity_id=str(ex.id),details={'previous_published':before,'published':published,'reason':'Owner explicitly requested student publication.'if published else'Release rollback; snapshots and student work retained.'}))
    db.flush()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exam-id',type=int,required=True);p.add_argument('--apply',action='store_true');p.add_argument('--rollback',action='store_true');a=p.parse_args()
    if a.apply:assert os.environ.get('SOPLAT_PROD_WRITE')=='1'
    manifest=json.loads((FOLDER/'exam.json').read_text());engine=connect()
    with Session(engine)as db:
        if not a.apply:db.execute(text('SET TRANSACTION READ ONLY'))
        ex=db.get(Exam,a.exam_id);items=validate(db,ex,manifest)
        image_count=0 if a.rollback else verify_images(items)
        before=ex.published
        with db.no_autoflush:
            ex.published=True;allowed,reason=can_start_new_attempt(db,ex);ex.published=before
        assert allowed,reason
        result={'exam_id':ex.id,'published_before':before,'publish_after':not a.rollback,'apply':a.apply,'questions':89,'points':115,'strict_timer':True,'duration_minutes':50,'verified_images':image_count,'can_start_when_published':allowed}
        if a.apply:
            change(db,ex,published=not a.rollback);db.commit()
            (OUT/('unpublish-result.json'if a.rollback else'publish-result.json')).write_text(json.dumps(result,indent=2))
        print(json.dumps(result))
    engine.dispose()
if __name__=='__main__':main()
