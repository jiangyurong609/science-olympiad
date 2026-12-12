"""Read-only, non-overwriting baseline for a reversible 2027 Division B subject revision."""
import argparse,json
from pathlib import Path
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from app.models.entities import Event,Course,Lesson,LessonVersion,Exam
from scripts.release_rm_station_exam import connect
from scripts.repair_dp_historical_metadata import protected

def main():
 p=argparse.ArgumentParser();p.add_argument('--event',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();assert not a.output.exists(),'Preserve the original release baseline'
 engine=connect()
 with Session(engine)as db:
  db.execute(text('SET TRANSACTION READ ONLY'))
  event=db.scalar(select(Event).where(Event.slug==a.event,Event.division=='B',Event.season==2027));assert event
  course=db.scalar(select(Course).where(Course.event_id==event.id));assert course;lessons=[]
  for l in db.scalars(select(Lesson).where(Lesson.event_id==event.id,Lesson.status=='published').order_by(Lesson.sequence,Lesson.id)):
   v=db.scalar(select(LessonVersion).where(LessonVersion.lesson_id==l.id,LessonVersion.version==l.current_version));assert v
   lessons.append({'id':l.id,'slug':l.slug,'title':l.title,'status':l.status,'current_version':l.current_version,'estimated_minutes':l.estimated_minutes,'version':{'content':v.content,'citations':v.citations}})
  exams=list(db.scalars(select(Exam).where(Exam.event_id==event.id).order_by(Exam.id)))
  result={'event':{'id':event.id,'slug':event.slug},'course':{'id':course.id,'current_version':course.current_version,'status':course.status,'summary':course.summary},'lessons':lessons,'exams':[{'id':e.id,'title':e.title,'published':e.published,'blueprint':e.blueprint,'protected':protected(db,e.id)}for e in exams]}
  a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=1,default=str)+'\n');print(json.dumps({'event':event.id,'course':course.id,'lessons':len(lessons),'exams':len(exams)}))
 engine.dispose()

if __name__=='__main__':main()
