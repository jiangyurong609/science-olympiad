"""Validate and publish ONE restored exam. Default is read-only; rollback unpublishes.

Requires the temporary private database tunnel. Never edits items, keys, attempts,
responses or immutable submissions. Keep a student browser open before/after release.
"""
import argparse
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import httpx
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from scripts.aws_recovery_operator import connect


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exam-id', type=int, required=True)
    p.add_argument('--apply', action='store_true')
    p.add_argument('--rollback', action='store_true')
    p.add_argument('--base-url', default='https://d3kji28jvjdz65.cloudfront.net')
    args = p.parse_args()
    if args.apply and (os.getenv('SOPLAT_PROD_WRITE') != '1' or os.getenv('SOPLAT_PROD_EXPOSE') != '1'):
        raise SystemExit('Production changes require SOPLAT_PROD_WRITE=1 and SOPLAT_PROD_EXPOSE=1')
    assert args.base_url in {'https://d3kji28jvjdz65.cloudfront.net', 'https://science-olympiad.com'}
    engine = connect()
    from app.models.entities import Exam, ExamItem, Question, AuditLog
    from app.services.student_visibility import can_start_new_attempt, classify_exam
    from app.services.scoring import is_gradeable
    from app.services.media_storage import playback_url
    with Session(engine, autoflush=False) as db:
        if not args.apply:
            db.execute(text('SET TRANSACTION READ ONLY'))
        exam = db.get(Exam, args.exam_id)
        assert exam and exam.event.season == 2027 and exam.event.division == 'B'
        before = exam.published
        report = {'exam_id': exam.id, 'title': exam.title, 'apply': args.apply,
                  'before': before, 'after': not args.rollback, 'rollback': args.rollback,
                  'student_work_changed': False}
        if not args.rollback:
            assert exam.blueprint.get('strict_timer') is True and exam.duration_minutes == 50
            assert classify_exam(db, exam) == exam.disposition, 'Stored classification differs from evidence'
            items = list(db.scalars(select(ExamItem).where(ExamItem.exam_id == exam.id).order_by(ExamItem.position)))
            assert len(items) == exam.blueprint['question_count']
            expected = exam.blueprint.get('total_points') or exam.blueprint.get('generated_original', {}).get('profile', {}).get('total_points')
            total = sum(float(i.snapshot['answer_spec']['points']) for i in items)
            assert expected is not None and total == float(expected), 'Point total mismatch'
            assets = {}
            for item in items:
                snap = item.snapshot
                q = db.get(Question, item.question_id)
                assert q and q.version == item.question_version
                assert is_gradeable(snap['question_type'], snap['answer_spec']), f'Unscorable item {item.position}'
                provenance = q.generation_provenance or {}
                assert snap.get('presentation', {}).get('topic') or provenance.get('topic') or provenance.get('topic_tags'), f'Missing topic {item.position}'
                assert not snap.get('figure_missing') and snap.get('scored', True)
                for asset in snap.get('assets', []):
                    assert asset.get('sha256'), 'Figure hash missing'
                    assets[asset['sha256']] = asset
            def verify(pair):
                digest, asset = pair
                if asset.get('storage_key'):
                    url = playback_url(asset['storage_key'])
                else:
                    path = asset.get('url', '')
                    assert path.startswith('/static/'), 'Unexpected public figure origin'
                    url = args.base_url + path
                response = httpx.get(url, timeout=40)
                if response.status_code != 200 or not response.headers.get('content-type', '').startswith('image/'):
                    raise ValueError('Figure is unavailable: ' + digest)
                assert hashlib.sha256(response.content).hexdigest() == digest, 'Live figure bytes differ'
                return digest
            with ThreadPoolExecutor(max_workers=4) as pool:
                verified = list(pool.map(verify, assets.items()))
            exam.published = True
            assert can_start_new_attempt(db, exam)[0], 'Startability gate refused release'
            report.update(items=len(items), points=total, live_figures=len(verified),
                          figure_hashes=verified, disposition=exam.disposition)
        else:
            exam.published = False
        if args.apply:
            exam.published_at = datetime.now(timezone.utc) if exam.published else exam.published_at
            db.add(AuditLog(action='aws_fresh_exam_unpublished' if args.rollback else 'aws_fresh_exam_published',
                entity_type='exam', entity_id=str(exam.id), details=report))
            db.commit()
        else:
            db.rollback()
        dest = Path('output/incidents/2026-12-17/exam-releases')
        dest.mkdir(parents=True, exist_ok=True)
        dest.joinpath(f'{args.exam_id}-{"rollback" if args.rollback else "publish"}-{"applied" if args.apply else "dry-run"}.json').write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps({k:v for k,v in report.items() if k != 'figure_hashes'}))
    engine.dispose()


if __name__ == '__main__':
    main()
