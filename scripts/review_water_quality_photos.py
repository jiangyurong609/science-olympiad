"""Blind visual identification followed by keyed diagnostic/rights-metadata review.

No publication, no human-SME claim, and no change to acquisition records.
"""
import argparse,hashlib,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from PIL import Image
from app.services.water_quality_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_heredity_course import digest
from scripts.prepare_water_quality_photos import GROUPS


def inputs(group,selection):
    records=[{**p,'role':'course'}for p in selection['course'][group]]
    records +=[{**p,'role':'exam-'+v}for v,photos in selection['papers'].items()if(p:=photos.get(group))]
    visible=[];photos=[]
    for p in records:
        raw=(ROOT/p['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==p['sha256']
        im=Image.open(io.BytesIO(raw)).convert('RGB');im.thumbnail((1500,1500));buffer=io.BytesIO();im.save(buffer,format='JPEG',quality=95);photos.append(buffer.getvalue())
        visible.append({'image_id':p['sha256'][:16],'role':p['role']})
    payload={'group':group,'expected_common_name':GROUPS[group][0],
             'official_rules':(ROOT/'docs/season_2027/manual_scope/water-quality-2027-effective.md').read_text(),
             'records':records,'images_in_order':visible,
             'assessment_boundary':'The rules require common-name identification. Request the most specific listed group where a generic grouper/parrotfish overlaps a separately listed organism. Supplied size measurements must be clearly synthetic survey records, never a claimed photographic scale. Crown-of-thorns is the recognizable Acanthaster planci complex common-name group; document modern cryptic-species names rather than demanding molecular identification from a photograph. Course references may be labeled; formal ID images must not disclose the common/scientific name in visible pixels. Exact image credits and full source references must be retained in the final product; this audit is not a legal guarantee or a publication approval.'}
    return payload,photos,visible,digest(payload)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only');args=parser.parse_args()
    for key in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
        value=dotenv_values(ROOT/'.env').get(key)
        if value:os.environ[key]=value
    from app.core.config import get_settings
    get_settings.cache_clear();provider=OpenAICompatibleProvider();selection=json.load(open(FOLDER/'photo-selection.json'))
    out=FOLDER/'photo-review';history=out/'independent-history';history.mkdir(exist_ok=True,parents=True)
    path=out/'independent-review.json';report=json.load(open(path))if path.exists()else{'checks':{}}
    def generate(system,payload,images):
        for attempt in range(3):
            try:return provider.generate_json_vision(system,json.dumps(payload,ensure_ascii=False),images,mime='image/jpeg',timeout=180).payload
            except Exception:
                if attempt==2:raise
                time.sleep(2)
    def run(group):
        payload,images,visible,sha=inputs(group,selection);old=report['checks'].get(group,{})
        if old.get('input_sha256')==sha and old.get('passed'):return group,old
        (history/(sha+'-input.json')).write_text(json.dumps(payload,indent=2)+'\n')
        blind=generate('Identify each pictured reef organism independently, using the supplied list of permitted common names and actual image pixels. No filenames, source descriptions or intended identities are supplied. Choose the most specific listed common name that the visible evidence supports. Some course references are labeled, but the exam images must work without an identity label. Return JSON {images:[{image_id:str,common_name:str,visible_features:[str],ambiguous:bool,alternative:str|null,embedded_identity_label:bool,reasoning:str}]}. Distinguish a whole animal from a close-up or a map. Acknowledge insufficient diagnostic detail rather than guessing.',{'allowed_names':[name for name,_ in GROUPS.values()],'images_in_order':visible},images)
        (history/(sha+'-blind-'+str(time.time_ns())+'.json')).write_text(json.dumps(blind,indent=2)+'\n')
        review=generate('Review these actual selected images and their retained source/licence metadata against the exact corrected 2027B Water Quality rules. Compare the independent blind identifications with the intended common-name group and source descriptions. For formal ID images require sufficient diagnostic visibility, no revealing embedded names and no defensible alternative listed group. Course references may have labels, collection rulers, multiple life phases or different growth forms, provided the intended subject and role are clear. Flag poor framing/contrast and crop-duplicate relationships across training and exams. Flag unrelated search results. Common names, not molecular species discrimination, control scope. Fish size thresholds require a supplied measurement; do not invent actual fish lengths from pixels. Open-licence metadata, creator, source URI, processing and exact image bytes must be retained; flag missing or restrictive licence records, but do not claim that a machine review is legal advice, human SME signoff or publication approval. Return JSON {passed:bool,errors:[{image_id:str,issue:str,repair:str}],warnings:[str],images:[{image_id:str,identity_supported:bool,diagnostic_visibility_sufficient:bool,role_appropriate:bool,licence_metadata_adequate:bool,reasoning:str}]}. Only substantive image, identity or licence-record defects fail; name spelling aliases should be explained accurately.',{**payload,'independent_blind':blind},images)
        checked={r['image_id']:r for r in review.get('images',[])};expected={r['image_id']for r in visible}
        complete=set(checked)==expected and all(all(row.get(k)is True for k in['identity_supported','diagnostic_visibility_sufficient','role_appropriate','licence_metadata_adequate'])for row in checked.values())
        result={'input_sha256':sha,'blind':blind,'review':review,'model':provider.model,'passed':complete and review.get('passed')is True and not review.get('errors'),'human_sme_approval':False}
        (history/(sha+'-review-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n');return group,result
    with ThreadPoolExecutor(max_workers=2)as pool:
        jobs={pool.submit(run,g):g for g in GROUPS if not args.only or args.only in g}
        for job in as_completed(jobs):
            group=jobs[job]
            try:group,result=job.result()
            except Exception as exc:result={'passed':False,'error':str(exc)}
            report['checks'][group]=result;path.write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps({'group':group,'passed':result['passed'],'errors':result.get('review',{}).get('errors'),'error':result.get('error')}),flush=True)


if __name__=='__main__':main()
