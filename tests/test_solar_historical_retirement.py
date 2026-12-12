import copy,hashlib,json
import pytest
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event,Exam,ExamItem
from scripts import retire_solar_historical as release
from scripts.repair_dp_historical_metadata import protected,restore
from test_teaching_drilldowns import setup_evidence


@pytest.mark.parametrize('integrity',[False,True])
def test_archive_requires_confirmed_stem_and_preserves_actual_submissions(client,tmp_path,monkeypatch,integrity):
 ids=setup_evidence();monkeypatch.setattr(release,'FOLDER',tmp_path)
 with SessionLocal()as db:
  if not db.get(Event,62):db.add(Event(id=62,slug='solar-history-test',name='Solar System',division='B',season=2027));db.flush()
  ex=db.get(Exam,ids['exam']);ex.event_id=62;db.flush()
  rows=list(db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id).order_by(ExamItem.position)))
  inventory={'items':[copy.deepcopy(r.snapshot)for r in rows]};audit={'exam_id':ex.id,'served_items':len(rows),'counts':{'outside_scope':0 if integrity else 1,'invalid_key':1 if integrity else 0},'input_sha256':'fixture-evidence'}
  before=protected(db,ex.id);original=copy.deepcopy(ex.blueprint)
  with pytest.raises(FileNotFoundError):release.archive(db,ex,inventory,audit)
  assert ex.published and protected(db,ex.id)==before
  folder=tmp_path/'historical-confirmed';folder.mkdir();path=folder/f'{ex.id}.json'
  confirmation={'exam_id':ex.id,'findings':[{'position':1,'stem_sha256':'wrong-hash','rule':'Exact manual','reason':'Fixture'}]};path.write_text(json.dumps(confirmation))
  if integrity:
   confirmation['findings'][0].update(kind='key_stimulus_unit_conflict',stored_key_sha256=hashlib.sha256(json.dumps(inventory['items'][0]['answer_spec'],sort_keys=True).encode()).hexdigest(),context_position=1,context_stem_sha256=hashlib.sha256(inventory['items'][0]['stem'].encode()).hexdigest())
   path.write_text(json.dumps(confirmation))
  with pytest.raises(AssertionError):release.archive(db,ex,inventory,audit)
  assert ex.published
  confirmation['findings'][0]['stem_sha256']=hashlib.sha256(inventory['items'][0]['stem'].encode()).hexdigest();path.write_text(json.dumps(confirmation))
  manifest=release.archive(db,ex,inventory,audit);db.flush();db.expire_all()
  assert not ex.published and protected(db,ex.id)==before
  restore(db,ex,manifest);db.flush()
  assert ex.published and ex.blueprint==original and protected(db,ex.id)==before
