"""Publish the complete B086 paper as an explicitly UNGRADED web preview.

No answer is fabricated, no question is dropped, and no disposition is promoted. The
ordinary timed/scored start endpoint stays closed. prepare is local; publish/rollback
default to read-only and require --apply plus SOPLAT_PROD_WRITE=1 to mutate production.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import shutil
from pathlib import Path

import httpx

from app.services.exam_preview import MODE
from scripts.import_rm_b086 import IMPORT_ID, OUT, SOURCE_SHA, SPEC, digest, validate, write_json

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "app/static/papers/rocks-and-minerals-b086"
URL = "/static/papers/rocks-and-minerals-b086/index.html"
TITLE = "Rocks and Minerals B — B086 Paper (Ungraded Preview)"
ACTION = "rm_b086_ungraded_preview_publish"


def prepare():
    spec = json.loads(SPEC.read_text())
    validate(spec)
    (WEB / "figures").mkdir(parents=True, exist_ok=True)
    for figure in spec["figures"].values():
        shutil.copy2(OUT / figure["file"], WEB / figure["file"])
    esc = html.escape
    questions = []
    for item in spec["items"]:
        context = spec["shared_contexts"].get(item.get("context_key"), "")
        figures = []
        for name in item["figure_files"]:
            figure = spec["figures"][name]
            figures.append(f'<figure><img src="figures/{esc(name)}" width="{figure["width"]}" height="{figure["height"]}" '
                           f'loading="lazy" alt="Original source figure, PDF page {figure["page"]}, image {figure["native_index"]}">'
                           '<figcaption>Original owner-provided Rocks and Minerals B paper</figcaption></figure>')
        notice = '<p class="item-notice">This item has an unresolved question, figure, or answer-key issue.</p>' if item["hold_reasons"] else ''
        if item["position"] == 57:
            notice += '<p class="item-notice">Image 4.1 is missing from the supplied source copy.</p>'
        questions.append(f'<section class="paper-question" data-question-index="{item["position"] - 1}" {"" if item["position"] == 1 else "hidden"}>'
                         f'<p class="kicker">Question {item["position"]} of 86 · {item["points"]:g} original points · ungraded</p>'
                         f'<p>{esc(item["section"])}</p>' + (f'<p class="context">{esc(context)}</p>' if context else '') +
                         f'<h2>{esc(item["stem"])}</h2>{notice}{"".join(figures)}'
                         f'<label for="notes-{item["position"]}">Scratch notes — not saved</label>'
                         f'<textarea id="notes-{item["position"]}" rows="5" placeholder="Your notes disappear when this page is closed or reloaded."></textarea></section>')
    options = ''.join(f'<option value="{i["position"]-1}">{i["position"]} · {i["points"]:g} original points</option>' for i in spec["items"])
    page = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rocks and Minerals B — B086 Paper | Fieldstone</title><link rel="stylesheet" href="/static/styles.css?v=64"><link rel="stylesheet" href="/static/theme.css?v=67">
<style>main{max-width:1040px;margin:32px auto;padding:0 24px 48px}h1{font-size:clamp(28px,4vw,42px);line-height:1.2}h2{font-size:20px;line-height:1.5;white-space:pre-line}.paper-question{padding:28px;background:var(--surface,#fff);border:1px solid #c9d2cb;border-radius:12px}.paper-question[hidden]{display:none}.context{line-height:1.65}.notice,.item-notice{padding:14px 18px;background:#fff5df;border:1px solid #c59442;border-radius:8px;color:#513c19}.paper-nav{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin:20px 0}.paper-nav select,.paper-nav button{padding:10px 16px}.paper-question figure{margin:24px 0}.paper-question img{display:block;width:auto;height:auto;max-width:100%;max-height:none;min-width:min(600px,100%)}figcaption{font-size:13px;margin-top:8px}textarea{display:block;width:100%;margin-top:10px;box-sizing:border-box}.paper-footer{margin-top:24px}.kicker{font-weight:700;font-size:14px}@media print{.paper-question[hidden]{display:block}.paper-nav,textarea,label{display:none}.paper-question{break-inside:avoid;margin:24px 0}}</style></head><body><main>
<a href="/courses/2027/rocks-and-minerals-b-2027#practice">← Rocks and Minerals practice</a>
<h1>Rocks and Minerals B — B086 Paper</h1>
<p class="notice"><strong>Ungraded paper preview</strong> · 86 questions · 375 original points · 24 original figures.<br>
This source copy contains clipped text, a missing diagram and unresolved answer-key errors. Use it to inspect the original paper or practise without scoring. No answers are saved or submitted, and this page does not affect grades or mastery. Some questions extend beyond the current Division B syllabus.</p>
<nav class="paper-nav" aria-label="Question navigation"><button id="previous" type="button">Previous</button><label for="question-select">Question</label><select id="question-select">''' + options + '''</select><button id="next" type="button">Next</button><span id="page-count" aria-live="polite">1 of 86</span></nav>
''' + '\n'.join(questions) + '''<p class="paper-footer">Original visible wording, numbering, point values and embedded image bytes are preserved from source PDF pages 183–204. The web layout differs from the graded PDF. Missing content has not been invented.</p></main>
<script>let current=0;const questions=[...document.querySelectorAll('[data-question-index]')];function show(n){current=Math.max(0,Math.min(questions.length-1,n));questions.forEach((q,i)=>q.hidden=i!==current);document.getElementById('question-select').value=String(current);document.getElementById('previous').disabled=current===0;document.getElementById('next').disabled=current===questions.length-1;document.getElementById('page-count').textContent=`${current+1} of ${questions.length}`;document.querySelector('.paper-nav').scrollIntoView({block:'start'});}document.getElementById('question-select').addEventListener('change',e=>show(Number(e.target.value)));document.getElementById('previous').addEventListener('click',()=>show(current-1));document.getElementById('next').addEventListener('click',()=>show(current+1));document.getElementById('previous').disabled=true;</script></body></html>'''
    for forbidden in ['Expected Answer:', 'Your Answer:', 'Awarded points:', 'source_key', 'proposed_reference_answer', '15.50']:
        if forbidden in page:
            raise ValueError("Private grading information leaked into public preview")
    (WEB / "index.html").write_text(page)
    manifest = {"url": URL, "source_sha256": SOURCE_SHA,
                "files": {str(p.relative_to(WEB)): digest(p.read_bytes()) for p in WEB.rglob('*') if p.is_file()}}
    write_json(OUT / "web-preview-manifest.json", manifest)
    return manifest


def check_live():
    manifest = json.loads((OUT / "web-preview-manifest.json").read_text())
    base = "https://science-olympiad.com" + URL.rsplit('/', 1)[0] + '/'
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        for name, expected in manifest["files"].items():
            response = client.get(base + name)
            response.raise_for_status()
            if digest(response.content) != expected:
                raise ValueError(f"Deployed preview differs from prepared bytes: {name}")
            if name.endswith('.png') and not response.headers.get('content-type', '').startswith('image/'):
                raise ValueError("Figure is not served as an image")
    return len(manifest["files"])


def publish(db, exam_id, live_files):
    from app.models.entities import AuditLog, Exam, ExamItem, Question
    from app.services.student_visibility import can_start_new_attempt
    from sqlalchemy import select
    from copy import deepcopy

    exam = db.get(Exam, exam_id)
    if not exam or exam.event_id != 61 or (exam.blueprint or {}).get('import_id') != IMPORT_ID:
        raise ValueError("Not the imported B086 paper")
    if exam.published:
        raise ValueError("Paper is already published; inspect instead of replaying")
    spec = json.loads(SPEC.read_text())
    validate(spec)
    rows = db.scalars(select(ExamItem).where(ExamItem.exam_id == exam_id).order_by(ExamItem.position)).all()
    if len(rows) != 86 or sum(r.snapshot['answer_spec']['points'] for r in rows) != 375:
        raise ValueError("Incomplete original paper snapshots")
    for row, item in zip(rows, spec['items']):
        q = db.get(Question, row.question_id)
        if not row.snapshot['stem'].endswith(item['stem']) or not q.generation_provenance.get('topic_tags'):
            raise ValueError("Source text/topic tags differ from prepared paper")
    before = {'published': exam.published, 'title': exam.title, 'blueprint': deepcopy(exam.blueprint)}
    exam.title = TITLE
    exam.blueprint = {**exam.blueprint, 'publication_mode': MODE, 'paper_preview_url': URL,
                      'preview_release': {'before': before, 'live_files_verified': live_files}}
    exam.published = True
    allowed, reason = can_start_new_attempt(db, exam)
    if allowed:
        raise ValueError("An ungraded preview must never create a scored attempt")
    db.add(AuditLog(action=ACTION, entity_type='exam', entity_id=str(exam.id), details={
        'publication_mode': MODE, 'url': URL, 'questions': 86, 'original_points': 375,
        'live_files_verified': live_files, 'scored_start_allowed': False,
        'rollback': f'SOPLAT_PROD_WRITE=1 .venv/bin/python -m scripts.publish_rm_b086_preview rollback --exam-id {exam.id} --apply'}))
    return {'exam_id': exam.id, 'published': True, 'publication_mode': MODE,
            'url': 'https://science-olympiad.com' + URL, 'scored_start_allowed': False, 'blocked_reason': reason}


def rollback(db, exam_id):
    from app.models.entities import AuditLog, Exam
    exam = db.get(Exam, exam_id)
    release = (exam.blueprint or {}).get('preview_release') if exam else None
    if not release or (exam.blueprint or {}).get('import_id') != IMPORT_ID:
        raise ValueError("No B086 preview release to roll back")
    before = release['before']
    exam.published, exam.title, exam.blueprint = before['published'], before['title'], before['blueprint']
    db.add(AuditLog(action=ACTION + '_rollback', entity_type='exam', entity_id=str(exam.id),
                    details={'retained_exam_id': exam.id, 'published': exam.published}))
    return {'exam_id': exam.id, 'published': exam.published, 'rows_retained': True}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=['prepare', 'check-live', 'publish', 'rollback'])
    ap.add_argument('--exam-id', type=int, default=474)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    if args.command == 'prepare':
        print(json.dumps({'prepared_files': len(prepare()['files']), 'url': URL}))
        return
    if args.command == 'check-live':
        print(json.dumps({'live_files_verified': check_live()}))
        return
    if args.apply and os.environ.get('SOPLAT_PROD_WRITE') != '1':
        raise ValueError('--apply requires SOPLAT_PROD_WRITE=1')
    if args.apply and args.command == 'publish' and os.environ.get('SOPLAT_PROD_EXPOSE') != '1':
        raise ValueError('Publication requires SOPLAT_PROD_EXPOSE=1')
    if not args.apply:
        print(json.dumps({'action': 'dry_run_no_writes', 'command': args.command, 'exam_id': args.exam_id,
                          'publication_mode': MODE, 'url': URL, 'scored_start_allowed': False}))
        return
    live_files = check_live() if args.command == 'publish' else 0
    from scripts.release_rm_station_exam import connect
    from sqlalchemy.orm import Session
    engine = connect()
    try:
        with Session(engine) as db:
            result = publish(db, args.exam_id, live_files) if args.command == 'publish' else rollback(db, args.exam_id)
            db.commit()
        write_json(OUT / ('web-publication.json' if args.command == 'publish' else 'web-rollback.json'), result)
        print(json.dumps(result, indent=2))
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
