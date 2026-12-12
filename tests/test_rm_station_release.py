from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.entities import AuditLog, Base, Event, Exam
from scripts.release_rm_station_exam import rollback_one


def test_release_rollback_restores_prior_paper_and_retains_replacement():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            event = Event(slug="rocks-and-minerals-b-2027", name="Rocks & Minerals",
                          division="B", season=2027)
            db.add(event)
            db.flush()
            old_blueprint = {"generation": "old", "retired": False}
            old = Exam(event_id=event.id, title="Old exam", question_ids=[], published=False,
                       disposition="machine_practice", blueprint=old_blueprint)
            db.add(old)
            db.flush()
            release_manifest = {"replaced_exam_id": old.id, "old_blueprint": old_blueprint,
                                "old_published": True, "figure_count": 40}
            new = Exam(event_id=event.id, title="New exam", question_ids=[], published=True,
                       disposition="machine_practice", blueprint={"quality_release": release_manifest})
            db.add(new)
            db.flush()
            old.published = False
            old.blueprint = {"generation": "old", "retired": True}
            db.flush()

            result = rollback_one(db, new.id)
            db.flush()

            assert result["restored_exam_id"] == old.id
            assert old.published is True and old.blueprint == old_blueprint
            assert new.published is False and new.blueprint["retired"] is True
            assert db.query(AuditLog).filter_by(action="rm_original_station_exam_release_rollback").count() == 1
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
