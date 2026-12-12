import copy
import pytest
from sqlalchemy import select
from app.core.database import SessionLocal
from app.models.entities import Event,Exam,ExamItem
from app.services.teaching_insights import historical_exclusion
from scripts.retire_anatomy_historical import archive
from scripts.repair_dp_historical_metadata import protected,restore
from test_teaching_drilldowns import setup_evidence

def test_anatomy_retirement_restores_metadata_and_preserves_all_work(client):
 ids=setup_evidence()
 with SessionLocal()as db:
  event=db.get(Event,53)
  if not event:
   event=Event(id=53,slug='anatomy-historical-retirement-fixture',name='Anatomy',division='B',season=2027);db.add(event);db.flush()
  ex=db.get(Exam,ids['exam']);ex.event_id=53;db.flush()
  rows=list(db.scalars(select(ExamItem).where(ExamItem.exam_id==ex.id).order_by(ExamItem.position)))
  inventory={'items':[copy.deepcopy(r.snapshot)for r in rows]}
  audit={'exam_id':ex.id,'served_items':len(rows),'counts':{'prior_system':len(rows),'current_system':0},'input_sha256':'scope-evidence'}
  before=protected(db,ex.id);original=copy.deepcopy(ex.blueprint)
  details=archive(db,ex,inventory,audit);db.flush();db.expire_all()
  assert not ex.published and ex.blueprint['season_fit']=='other_season_format_only'
  assert protected(db,ex.id)==before
  restore(db,ex,details);db.flush()
  assert ex.published and ex.blueprint==original and protected(db,ex.id)==before
  inventory['items'][0]['stem']='Changed source'
  with pytest.raises(AssertionError,match='changed since audit'):archive(db,ex,inventory,audit)

def test_incomplete_anatomy_import_remains_history_not_current_readiness():
 assert historical_exclusion('2027','', 'anatomy-2026-11-30').startswith('Incomplete historical import')
 assert historical_exclusion('2027','',None)is None
