"""Apply retained copyedit proposals to drafts, preserving pre-edit bytes."""
import hashlib,json
from app.services.remote_sensing_content import FOLDER
from scripts.build_heredity_course import digest
from scripts.build_remote_sensing_exam_sections import CLUSTERS

def main():
 suite=json.load(open(FOLDER/'exams.json'))
 for t in suite['tests']:
  proposal=json.load(open(FOLDER/'language-repair'/(t['test_id']+'.json')));assert proposal['source_test_sha256']==digest(t),'Copyedit is stale'
  edits={i['position']:i for i in proposal['result']['items']};paper=t['test_id'].rsplit('-',1)[1]
  for cluster_index,(category,key,*_)in enumerate(CLUSTERS):
   path=FOLDER/'exam-drafts'/f'{paper}-{category}-{key}.json';raw=path.read_bytes();record=json.loads(raw)
   for offset,item in enumerate(record['draft']['items']):
    pos=cluster_index*5+offset+1;old=t['items'][pos-1];new=edits[pos];item.update(stem=new['stem'],choices=new['choices'])
    if item['question_type']=='single_choice':item['correct_index']=old['correct_index'];item['answer']=new['choices'][old['correct_index']]
   (FOLDER/'exam-repair'/(path.stem+'-before-language-'+hashlib.sha256(raw).hexdigest()+'.json')).write_bytes(raw)
   record['language_repair_input_sha256']=proposal['input_sha256'];path.write_text(json.dumps(record,indent=2)+'\n')
 print('Copyedit applied to drafts; exact scientific, blind and whole-paper approval remains mandatory.')
if __name__=='__main__':main()
