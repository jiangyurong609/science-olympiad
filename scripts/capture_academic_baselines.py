"""Read-only baseline for the remaining academic subjects; never overwrite history."""
import argparse,json
from pathlib import Path
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from app.models.entities import Event,Course,Lesson,LessonVersion,Exam
from scripts.release_rm_station_exam import connect
from scripts.repair_dp_historical_metadata import protected
ROOT=Path(__file__).resolve().parents[1]
SUBJECTS=['water-quality','remote-sensing','botany','circuit-lab','crime-busters','food-science','codebusters']
def main():
 p=argparse.ArgumentParser();p.add_argument('--only');a=p.parse_args();engine=connect()
 with Session(engine)as db:
  db.execute(text('SET TRANSACTION READ ONLY'))
  for name in SUBJECTS:
   if a.only and a.only!=name:continue
   out=ROOT/'output/academic-expansion-2026-11-29'/name;out.mkdir(exist_ok=True);path=out/'before.json'
   if path.exists():print(json.dumps({'subject':name,'retained_existing_baseline':True}));continue
   event=db.scalar(select(Event).where(Event.slug==name+'-b-2027',Event.season==2027,Event.division=='B'));assert event,name
   course=db.scalar(select(Course).where(Course.event_id==event.id));assert course
   lessons=[]
   for l in db.scalars(select(Lesson).where(Lesson.event_id==event.id,Lesson.status=='published').order_by(Lesson.sequence)):
    v=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==l.id,LessonVersion.version==l.current_version));assert v
    lessons.append({'id':l.id,'slug':l.slug,'title':l.title,'status':l.status,'current_version':l.current_version,'estimated_minutes':l.estimated_minutes,'version':{'content':v.content,'citations':v.citations}})
   exams=list(db.scalars(select(Exam).where(Exam.event_id==event.id).order_by(Exam.id)))
   result={'event':{'id':event.id,'slug':event.slug},'course':{'id':course.id,'current_version':course.current_version,'status':course.status,'summary':course.summary},'lessons':lessons,'exams':[{'id':e.id,'title':e.title,'published':e.published,'blueprint':e.blueprint,'protected':protected(db,e.id)}for e in exams]}
   path.write_text(json.dumps(result,indent=1,default=str)+'\n');print(json.dumps({'subject':name,'event':event.id,'course':course.id,'published_lessons':len(lessons),'exams':len(exams),'published_exams':sum(e.published for e in exams)}))
  db.rollback()
 engine.dispose()
if __name__=='__main__':main()
