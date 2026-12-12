from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.entities import Base, Course, CourseUnit, Event, Lesson, PracticeSet, Skill
from scripts.rollback_rm_quality_content import restore_manifest


def test_course_rollback_restores_previous_versions_without_deleting_work():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            event = Event(slug="rm-b-2027", name="Rocks & Minerals", division="B", season=2027)
            db.add(event)
            db.flush()
            course = Course(event_id=event.id, slug="rm-b-2027", title="Rocks & Minerals")
            db.add(course)
            db.flush()
            unit = CourseUnit(course_id=course.id, slug="unit", title="Unit")
            db.add(unit)
            db.flush()
            lesson = Lesson(event_id=event.id, slug="photo-lab", title="New title", summary="New",
                            status="published", disposition="unreviewed_practice", disposition_version=2,
                            current_version=2, sequence=20, estimated_minutes=20)
            db.add(lesson)
            db.flush()
            skill = Skill(course_id=course.id, unit_id=unit.id, slug="photo-lab", name="Skill",
                          description="New", sequence=20, weight=1, status="review_required")
            db.add(skill)
            practice = PracticeSet(event_id=event.id, slug="lab", title="New", summary="New",
                                   status="published", current_version=2, estimated_minutes=20)
            db.add_all([skill, practice])
            db.flush()

            manifest = {"event_id": event.id,
                "lessons": [{"id": lesson.id, "slug": lesson.slug, "expected_after_version": 2,
                    "before": {"title": "Old title", "summary": "Old", "status": "published",
                        "current_version": 1, "sequence": 10, "estimated_minutes": 12,
                        "disposition": "unreviewed_practice", "disposition_version": 1}}],
                "skills": [{"id": skill.id, "slug": skill.slug, "before": {"unit_id": unit.id,
                    "concept_id": None, "description": "Old", "sequence": 10, "weight": 1.0,
                    "status": "published", "prerequisites": []}}],
                "practice_sets": [{"id": practice.id, "slug": practice.slug, "expected_after_version": 2,
                    "before": {"title": "Old", "summary": "Old", "status": "published",
                        "current_version": 1, "estimated_minutes": 10, "concept_id": None,
                        "practice_type": "identification"}}]}
            changes = restore_manifest(db, manifest)
            db.flush()
            assert len(changes) == 3
            assert (lesson.title, lesson.current_version, lesson.disposition_version) == ("Old title", 1, 1)
            assert (skill.status, skill.description, skill.sequence) == ("published", "Old", 10)
            assert (practice.title, practice.current_version, practice.status) == ("Old", 1, "published")
            assert lesson.id and skill.id and practice.id
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
