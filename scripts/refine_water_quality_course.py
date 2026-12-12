"""Repair exact saved course critiques; keep all rejected drafts and reviews."""
import argparse,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from app.services.water_quality_content import ROOT,FOLDER,datasets
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_water_quality_course import CACHE,SOURCES,FIGURES,SYSTEM,source_refs
from scripts.build_heredity_course import digest

FOCUS='''CRITICAL TASK BOUNDARY: Write ONLY the specifically named lesson below. The complete course has16lessons; the full manual is context, not a checklist to teach in every lesson. Cover exactly this lesson.coverage. Remove unrelated reef-taxonomy, salinometer, monitoring and treatment summaries when those belong to other lessons. Do not describe coverage you do not teach. For example, water-treatment must teach treatment mechanisms/comparisons and test treatment choices; it must NOT become a general course overview. Pollution-management must assess choosing controls, not just monitoring. Salinity-oxygen need not teach salinometer safety, but must clearly distinguish marineg/kg fromdeviceg/100mLFINALsolution. The separate device lesson teaches complete physical constraints. Organism chapters teach only their specified3–5groups, not all23. Each of3MCchecks must test a central intended lesson skill with plausible similarly detailed distractors, not obvious overclaim rejection. ALL attached figure data must exactly match supplied figure_data; use image_kinds=[]if a check contains its own different data. A label in a teaching gallery is permitted. Surface+bottomsalinities establish stratification, not a continuous profile or circulation-class certainty. Do not call a bleached living coral’s skeleton exposed: skeleton shows through living translucent tissue after symbiont/pigment loss. Photosynthesis removesCO₂and tends to raise pH; absorbing additional atmosphericCO₂lowerspH. Ωusesactivities, not unqualifiedconcentrations; carbonate-system estimation needs sufficient independent parameters and conditions. No unsupported universal thresholds or attribution from one sample. Use named suppliedsources only, not links from their footnotes. Return the full requested draft JSONschema, not patches. Retain concise worked reasoning and genuinely different transfer. Respond to substantive critique without adding unrelated material or repetitive disclaimers.'''


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only');args=parser.parse_args()
    for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
        v=dotenv_values(ROOT/'.env').get(k)
        if v:os.environ[k]=v
    from app.core.config import get_settings
    get_settings.cache_clear();provider=OpenAICompatibleProvider()
    outline=json.load(open(FOLDER/'course-outline.json'));report=json.load(open(FOLDER/'course-review/review.json'))['checks'];index=json.load(open(CACHE/'index.json'));parts=FOLDER/'lesson-drafts'
    def run(l):
        slug=l['slug'];key='water-core-2027-'+slug;critique=report[key];old=json.load(open(parts/(slug+'.json')))
        refs=[ref for u in SOURCES[slug]for ref in source_refs(u,index)]
        payload={'TASK':'Write only '+l['title']+'; exact required coverage is lesson.coverage. This is one chapter, not the whole event.',
                 'lesson':l,'primary_sources':refs,'figure_data':{k:datasets()[k]for k in FIGURES.get(slug,[])},'rejected_draft':old['draft'],'critique':critique,
                 'source_cautions':json.load(open(FOLDER/'source-cautions.json')),'official_rules_context':(ROOT/outline['rules']).read_text()}
        sha=digest([SYSTEM,FOCUS,payload]);history=parts/'repairs';history.mkdir(exist_ok=True)
        (history/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');error=None;draft={}
        for attempt in range(3):
            try:
                draft=provider.generate_json(SYSTEM+'\n'+FOCUS,json.dumps(payload if not error else{**payload,'rejected_repair':draft,'required_repair':error},ensure_ascii=False)).payload
                (history/(sha+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(draft,indent=2)+'\n')
                assert len(draft['checks'])==3 and 4<=len(draft['cards'])<=6
                assert all(len(c['choices'])==4 and len(set(c['choices']))==4 and isinstance(c['correct_index'],int)and 0<=c['correct_index']<4 and set(c.get('image_kinds',[]))<=set(FIGURES.get(slug,[]))for c in draft['checks'])
                allowed=SOURCES[slug]+['https://www.soinc.org/events/rules-corrections','https://soinc.org/events/rules-corrections']
                assert draft['citations']and all(c['url']in allowed for c in draft['citations']),allowed
                assert 1<=len(draft['reading'])<=2 and all(c['url']in SOURCES[slug]for c in draft['reading']),SOURCES[slug]
                (history/(slug+'-before-'+str(time.time_ns())+'.json')).write_text(json.dumps(old,indent=2)+'\n')
                (parts/(slug+'.json')).write_text(json.dumps({'input_sha256':sha,'editorial_repair_of':old['input_sha256'],'draft':draft},indent=2)+'\n')
                return slug
            except Exception as exc:
                error=type(exc).__name__+': '+str(exc)
                if attempt==2:raise
                time.sleep(2)
    lessons=[l for l in outline['lessons']if not report.get('water-core-2027-'+l['slug'],{}).get('passed')and('water-core-2027-'+l['slug'])in report and(not args.only or args.only in l['slug'])]
    with ThreadPoolExecutor(max_workers=3)as pool:
        fs={pool.submit(run,l):l['slug']for l in lessons}
        for job in as_completed(fs):
            try:print(json.dumps({'repaired':job.result()}),flush=True)
            except Exception as exc:print(json.dumps({'lesson':fs[job],'error':str(exc)}),flush=True)

if __name__=='__main__':main()
