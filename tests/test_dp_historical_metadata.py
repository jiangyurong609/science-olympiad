import hashlib
from app.core.database import SessionLocal
from app.models.entities import Exam,Question
from scripts.repair_dp_historical_metadata import annotate,archive,label,restore,protected
from test_teaching_drilldowns import setup_evidence

def test_topic_metadata_and_archival_are_reversible_without_changing_submissions(client):
 ids=setup_evidence()
 with SessionLocal() as db:
  ex=db.get(Exam,ids['exam']);q=db.get(Question,ids['questions'][0]);original=q.generation_provenance
  before=protected(db,ex.id)
  old_title=ex.title;renamed=label(ex,'Readable source title');db.flush();assert protected(db,ex.id)==before
  restore(db,ex,renamed);assert ex.title==old_title
  rows=[{'exam_id':ex.id,'question_id':q.id,'version':q.version,'stem_sha256':hashlib.sha256(q.stem.encode()).hexdigest(),'topic':'groundwater'}]
  tags=annotate(db,ex.id,rows);held=archive(db,ex,'Incomplete original import; retain historical work.');db.flush();db.expire_all()
  assert protected(db,ex.id)==before and not db.get(Exam,ex.id).published
  restore(db,ex,held);restore(db,ex,tags);db.flush()
  assert ex.published and q.generation_provenance==(original or {})
  assert protected(db,ex.id)==before
