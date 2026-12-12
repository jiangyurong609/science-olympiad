"""Audit one exact photo per vision call to prevent multi-image attribution drift.

Retain the earlier grouped review. Verify file/provenance facts in code rather
than asking a vision model to infer pixel dimensions or multi-result API hashes.
This is scientific/editorial screening, never human SME or legal approval.
"""
import argparse,hashlib,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from PIL import Image
from app.services.water_quality_content import ROOT,FOLDER
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_heredity_course import digest
from scripts.prepare_water_quality_photos import GROUPS

PROTOCOL='water-single-photo-blind-keyed-v2'

def bind(record):
    raw=(ROOT/record['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==record['sha256']
    with Image.open(io.BytesIO(raw))as im:
        assert im.size==(record['width'],record['height'])
        im=im.convert('RGB');im.thumbnail((1500,1500));buffer=io.BytesIO();im.save(buffer,format='JPEG',quality=95)
    candidate=ROOT/record['candidate_record'];group=candidate.stem
    response=candidate.parent/(group+'-commons-response.json');body=json.load(open(response))
    assert hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()==record['source_response_sha256']
    matches=[v for v in body['query']['pages'].values()if v['title']==record['commons_title']]
    assert len(matches)==1;info=matches[0]['imageinfo'][0]
    assert info['sha1']==record['commons_original_sha1']
    meta=info['extmetadata'];assert meta['LicenseShortName']['value']==record['license']
    allowed=record['license']in['Public domain','CC0']or record['license'].startswith(('CC BY ','CC BY-SA '))
    assert allowed and record['artist'] and record['source_url']
    # A public-domain status is stated on the retained file description page;
    # absence of an optional API LicenseUrl does not negate that statement.
    rights=record['license_url']or record['source_url']+'#Licensing'
    facts={'exact_file_hash_verified':True,'exact_dimensions_verified':True,
           'original_image_sha1_bound_to_retained_api_response':True,
           'rights_statement_url':rights,'open_status':record['license'],
           'batch_response_note':'source_response_sha256 hashes a multi-result Commons query response. Different files in that response legitimately share it; local sha256 and original sha1 identify individual image bytes.',
           'licence_policy':'CC BY and CC BY-SA are permitted with visible attribution and licence/source links. Share-alike is not an NC or ND restriction. No claim of unrestricted licensing.'}
    return buffer.getvalue(),facts


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only');parser.add_argument('--adjudicate-failed',action='store_true');parser.add_argument('--keyed-only',action='store_true');args=parser.parse_args()
    for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
        v=dotenv_values(ROOT/'.env').get(k)
        if v:os.environ[k]=v
    from app.core.config import get_settings
    get_settings.cache_clear();provider=OpenAICompatibleProvider()
    selection=json.load(open(FOLDER/'photo-selection.json'));records=[]
    for group,es in selection['course'].items():records.extend([{**e,'role':'course'}for e in es])
    for paper,es in selection['papers'].items():records.extend([{**e,'role':'exam-'+paper}for e in es.values()])
    folder=FOLDER/'photo-review';history=folder/'single-image-history';history.mkdir(exist_ok=True,parents=True)
    path=folder/'single-image-review.json';report=json.load(open(path))if path.exists()else{'protocol':PROTOCOL,'checks':{}}
    def generate(system,payload,image):
        for attempt in range(3):
            try:return provider.generate_json_vision(system,json.dumps(payload,ensure_ascii=False),[image],mime='image/jpeg',timeout=180).payload
            except Exception:
                if attempt==2:raise
                time.sleep(2)
    def run(p):
        image,facts=bind(p);group=p['rule_group']
        previous=report['checks'].get(p['sha256'],{})
        if args.keyed_only and previous.get('passed')and previous.get('record')==p:return p['sha256'],previous
        context={'request_most_specific_listed_name':True,'fish_length_measurement':'Formal generic grouper/parrotfish questions will explicitly supply a SYNTHETIC45cm survey record. This is not an inferred length of the photographed fish. Assess morphology here, not a missing photographic scale. Named Nassau/barramundi/bumphead groups require their most specific listed name regardless of overlapping broad groups.','course_caption':'Course galleries explicitly label their teaching subject and life phase; formal photos have generic captions.'}
        payload={'protocol':PROTOCOL,'record':p,'verified_file_and_source_facts':facts,'presentation_contract':context}
        if args.keyed_only:payload.update(method='Independent source/pixel/role review without a blind answer as an anchor. Earlier blind guesses remain retained; separate full-exam blind solving is still mandatory before publication.',task='Does this actual photo support the intended record.rule_group for its explicitly stated role? A COURSE reference is labeled and may contain a taxon label. An EXAM identification image must not contain an identity label. Judge this image against the intended key and source; no blind-solver identity is supplied in this call.')
        previous=report['checks'].get(p['sha256'],{})
        if args.adjudicate_failed and not previous.get('passed'):
            payload['adjudication_instruction']='Retain the earlier failed review. Determine whether it identifies a defect in the actual photo/presentation, or an error made only by the blind solver. An incorrect blind guess is not itself an image defect when morphology and independent source support an unambiguous identity. Explain disagreement in warnings; do not rewrite a blind answer. If the actual image remains ambiguous for its role, fail it. The role is '+p['role']+'. COURSE images are explicitly labeled teaching references; an embedded taxon name is allowed for COURSE, prohibited for EXAM. No requirement to replace a suitable teaching photo merely because a model got its identity wrong.'
            payload['previous_findings']=previous.get('review',{})
        sha=digest(payload);key=p['sha256'];old=report['checks'].get(key,{})
        if old.get('input_sha256')==sha and old.get('passed'):return key,old
        (history/(sha+'-input.json')).write_text(json.dumps(payload,indent=2)+'\n')
        blind=previous.get('blind',{})if args.keyed_only else generate('Identify the ONE pictured reef organism independently. Use the supplied list of allowed common names. Choose the most specific listed group supported by morphology. Do not see intended names, metadata or keys. Recognize broad grouper/parrotfish overlap with separately listed Nassau/barramundi/bumphead names. Return JSON {common_name:str,visible_features:[str],ambiguous:bool,alternative:str|null,embedded_identity_label:bool,reasoning:str}. Do not infer a fish length from pixels. A photographer watermark is not an organism name.',{'allowed_names':[v[0]for v in GROUPS.values()]},image)
        (history/(sha+'-blind-'+str(time.time_ns())+'.json')).write_text(json.dumps(blind,indent=2)+'\n')
        review=generate('Review this ONE exact selected photo, intended corrected2027BWaterQuality common-name group and independent identification. Check visible diagnostic features carefully, not merely whether a model answer differs. A blind disagreement is evidence to investigate; it does not automatically establish a wrong source identity. For formal IDs require sufficient morphology to distinguish listed alternatives and no embedded identity names; replace ambiguous photos. Course references may be labeled examples of a particular species/life phase and can include teaching comparisons. Do not demand molecular discrimination in crown-of-thorns species complex. Do not invent missing files, pixel dimensions or corrupted hashes: deterministic file/source checks are supplied. Metadata recorded public-domain from a Commons file page is traceable via that page’s Licensing section even if its optional LicenseUrl is empty. CC BY/SA are allowed with retained visible attribution. CC0 authors may retain copyright but waive rights; Copyrighted=True alone is not a contradiction. Flag actually restrictive or unsupported rights, not imaginary unrestricted-asset rules. Return JSON {passed:bool,errors:[{issue:str,repair:str}],warnings:[str],identity_supported:bool,diagnostic_visibility_sufficient:bool,role_appropriate:bool,licence_metadata_adequate:bool,reasoning:str}. No human SME or legal approval.',{**payload,'expected_common_name':GROUPS[group][0],**({}if args.keyed_only else{'independent_blind':blind})},image)
        passed=review.get('passed')is True and not review.get('errors')and all(review.get(k)is True for k in ['identity_supported','diagnostic_visibility_sufficient','role_appropriate','licence_metadata_adequate'])
        result={'input_sha256':sha,'record':p,'verified_facts':facts,'blind':blind,'review':review,'passed':passed,'human_sme_approval':False,'model':provider.model}
        (history/(sha+'-review-'+str(time.time_ns())+'.json')).write_text(json.dumps(result,indent=2)+'\n');return key,result
    with ThreadPoolExecutor(max_workers=3)as pool:
        jobs={pool.submit(run,p):p for p in records if not args.only or args.only in p['rule_group']}
        for job in as_completed(jobs):
            p=jobs[job]
            try:key,result=job.result()
            except Exception as exc:key=p['sha256'];result={'passed':False,'error':str(exc),'record':p}
            report['checks'][key]=result;path.write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps({'group':p['rule_group'],'role':p['role'],'sha':key[:16],'passed':result['passed'],'errors':result.get('review',{}).get('errors'),'error':result.get('error')}),flush=True)

if __name__=='__main__':main()
