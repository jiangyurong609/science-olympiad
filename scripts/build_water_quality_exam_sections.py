"""Draft original 2027 marine/estuary paper clusters; no DB writes or approval."""
import argparse,io,json,os,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from dotenv import dotenv_values
from PIL import Image
from app.services.water_quality_content import ROOT,FOLDER,asset,datasets
from app.services.model_provider import OpenAICompatibleProvider
from scripts.build_water_quality_course import CACHE,SOURCES
from scripts.build_heredity_course import digest

# Four ecology clusters, one reef reasoning cluster, four monitoring clusters.
# Each5items: four ecology/monitoring clusters total20items30points.
CLUSTERS=[
 ('ecology','estuary',['estuary-pathways'],['estuary'],[1,1,1,1,3],['single_choice']*4+['short_answer'],'Compare salt-wedge, partial and well-mixed profiles; watershed/groundwater paths, density versus mixing, residence-time and habitat tolerance. Actual supplied surface/bottom data; never infer unsampled vertical detail or identify one pollution cause uniquely.'),
 ('ecology','nutrients',['food-webs-nutrients'],['enrichment'],[1,1,1,1,3],['single_choice']*4+['short_answer'],'Interpret actual nutrient-enrichment data and uncertainty, N fixation versus uptake, nitrification/denitrification with conditions, trophic roles and energy transfer. Distinguish third-order consumer from third-order carnivore. Shared data, independent questions, no question giving another answer.'),
 ('ecology','pollution',['pollution-management'],[],[1,1,1,1,3],['single_choice']*4+['short_answer'],'Five different unfamiliar coastal management situations: point/nonpoint load and sediment controls, harmful algal bloom/species mechanism, PFAS/pharmaceutical persistence and intervention limitations, allfive ocean gyres/dispersed debris versus solid island, plausible source attribution and controls. Synthesize rather than memorize unsupported chemical half-lives.'),
 ('ecology','treatment',['water-treatment','food-webs-nutrients'],[],[1,1,1,3,3],['single_choice']*3+['short_answer']*2,'Treatment comparison: coagulation/flocculation, settling, filtration, disinfection and biological wastewater treatment, nutrient fate, processes not universal trace-chemical removal; food-web/community interaction and management tradeoffs. Original quantitative/causal evidence, no more repeated pollution questions.'),
 ('reef','reasoning',['reef-health','reef-grazers','reef-fishes','regional-reef-fishes','reef-invertebrates','reef-colonies-clams','reef-survey'],['reef_survey'],[3]*5,['short_answer']*5,'Five distinct short three-component tasks.1: compare bleached living/recently killed/algal coral and a follow-up.2: use actual survey areas/counts to normalizefishdensity and assess fishing inference.3: infer ecological interaction involving coral-eating COTS and triton with limits of predator-control evidence.4: compare representative life cycles/feeding of giantclam, demosponge and flamingotongue (mantle vs shell) with enough supplied context to apply.5: geographic/range and life-phase/feeding differences among listed reef groups not in that paper’s15photoIDs; do not require every natural-history fact about arbitrary species. Each task explicitly asks3independent components.'),
 ('monitoring','profiles',['salinity-oxygen'],['oxygen'],[1,1,1,1,3],['single_choice']*4+['short_answer'],'Actual depth/temperature/salinity/DO plot: stratification, production/consumption/mixing, solubility versus percent saturation, species-dependent oxygen stress and sampling controls. Do not infer universal toxicity thresholds or causation from one profile.'),
 ('monitoring','carbonate',['carbonate-chemistry'],['carbonate','diel'],[1,1,1,1,3],['single_choice']*4+['short_answer'],'pH, carbonate/bicarbonate, alkalinity/buffering and suppliedΩ. Dielphotosynthesis/respiration versus alternative processes;Ω<1thermodynamic tendency not guaranteed dissolution rate. No numericΩfrompHalone. Source-grounded mechanism and confounders.'),
 ('monitoring','storm',['monitoring-evidence','monitoring-methods'],['monitoring'],[1,1,1,1,3],['numeric','numeric','single_choice','single_choice','short_answer'],'Use actual supplied storm table: oneconcentrationratio andonenitrate-Nload calculation inrequestedunits with explicitL/m³conversion; oneBODvsDO task; onefecal-indicator inference/control and onequality-control/sampling design. Give full numeric units/precision; numerical fields result-only, no promisedmethodcredit.'),
 ('monitoring','methods',['monitoring-methods'],[],[1,1,1,3,3],['numeric','numeric','numeric','short_answer','short_answer'],'Five distinct unfamiliar monitoring problems: total=suspended+dissolvedsolids arithmetic; titration/standard-calibration or BOD dilution calculation with complete stipulated data/equation; reporting/detection-limit orsalinity mixing calculation with explicitmassbasis; phosphate/nitrate nutrients and method-purpose limitations; turbidityvsTSS distinction with calibration/controls. No samplecollection or physicallab credit claimed. All11officialmonitoringparameterscoveredacross20items.'),
]
SYSTEM='''Write only the requested cluster of an ORIGINAL Science Olympiad Water Quality Division B2027 MARINE/ESTUARY paper. Exact corrected official rules control scope; source_cautions override handout oversimplifications. Two ClassIIcalculators, one8.5x11double-sidedreference sheet, team2, strict50minutes. Written paper60questions90points, equal30ecology/30reefID-and-ecology/30monitoring. Physical salinometer10points not awarded online.15photoIDsareassembledseparately; do not generate them here. ReturnJSON {items:[{stem:str,question_type:"single_choice"|"numeric"|"short_answer",choices:[str],correct_index:int|null,answer:str,explanation:str,points:int,rubric_criteria:[str],tolerance:number|null,science_source:str,science_sources:[str],tier:"easy"|"medium"|"hard",data_interpretation:bool,figures:[str],teaching_topic:str,coverage:[str]}],coverage:[str],limitations:[str]}. EXACT5items in suppliedtype/pointsorder. MCfourdistinctplausiblechoices,singlebest,answerexactselectedchoice. Numericfiniteanswer,explicitunits/precisionandappropriateabsolute tolerance; no writtenmethodcreditpromisein numericfield. Every3pointwrittenitem explicitlyasksTHREEindependentconcisecomponents, exactly3onepointcriteria; no duplicated credit, semanticallyequivalentsvalid. Sufficient data/equations in stem or attached readablefigure. Private model data/sourcemetadata not automatically visible; do not relyonitwithoutdisplay. Charts are synthetic, notempiricalsiteclaims. Onlypermittedfigurekeys; refer by descriptive names, notinventedfigure numbers. Tasksmustbechallengingregionalapplication/analysiswithsomehigher-order synthesis, no specialisttrivia and atmost1easytaskpercluster. Concisestemsthatfit50minwith15photoIDsand15three-componentexplanations. Fourreefbiologicalmodelsneedaccuratefeeding/lifecyclesandindicatorlimits. Use exactsuppliedscientificURLs only; citationsintextarenotneeded. Manualdoesnotguaranteecorrecthandoutkeys. Stateuncertainty, conditionalinference, calibrationandunits. NitratesmgNvsnitrateionmustbeclear,total/TSS/TDSdistinguished, BODvsinstantDO,seawaterg/kgdistinctfromNaClg/100mLfinalsolution.Ωfromsuppliedcarbonateoutputs,notpHalone. DOthresholdsnotuniversal. Fecalindicatornotaspecificpathogen; HABnotallalgae. CorrectspinyPalinuridaelobsters, commonnamesandmostspecificlistedoverlappinggroups. Neverinferphotofishsize; suppliedsyntheticfieldlengthonly. Photostimuliareseparate,do notrefer tomissingorganismphoto. No humanSME/empiricalcalibrationclaims. Training is only avoidance context; use newscenariosandnumbers.'''


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only');parser.add_argument('--recover-raw',action='store_true');args=parser.parse_args()
    for k in ['OPENAI_API_KEY','OPENAI_COMPATIBLE_BASE_URL','OPENAI_MODEL']:
        v=dotenv_values(ROOT/'.env').get(k)
        if v:os.environ[k]=v
    from app.core.config import get_settings
    get_settings.cache_clear();provider=OpenAICompatibleProvider();index=json.load(open(CACHE/'index.json'))
    rules=(ROOT/'docs/season_2027/manual_scope/water-quality-2027-effective.md').read_text();parts=FOLDER/'exam-drafts';parts.mkdir(exist_ok=True,parents=True)
    def run(v,c):
        category,key,slugs,kinds,points,types,focus=c;name=f'{v}-{category}-{key}';urls=list(dict.fromkeys(u for s in slugs for u in SOURCES[s]))
        refs=[{'url':u,'title':index[u]['title'],'text':(CACHE/index[u]['text_file']).read_text()[:35000]}for u in urls];assert all(index[u]['usable']for u in urls)
        figures={k:asset(k,v+1,private=True)for k in kinds};images=[]
        for f in figures.values():
            im=Image.open(ROOT/f['file']).convert('RGB');im.thumbnail((1500,1500));b=io.BytesIO();im.save(b,format='JPEG',quality=95);images.append(b.getvalue())
        training=[json.load(open(p))['draft']for s in slugs if(p:=FOLDER/'lesson-drafts'/(s+'.json')).exists()]
        payload={'official_rules':rules,'source_cautions':json.load(open(FOLDER/'source-cautions.json')),'paper':v,'cluster':key,'focus':focus,'question_types_in_order':types,'points_in_order':points,'primary_sources':refs,'figure_order':kinds,'private_model_records':{k:datasets(v+1)[k]for k in kinds},'teaching_topics':['water_'+s.replace('-','_')for s in slugs],'training_for_avoidance':training,'variation':'Paper1forwardinferenceandsamplingdesign;Paper2competinghypothesesandinverse/error-diagnosis. Differentnewscenarios, notrenaming.'}
        sha=digest([SYSTEM,payload]);path=parts/(name+'.json')
        if path.exists()and json.load(open(path)).get('input_sha256')==sha:return name
        (parts/(sha+'-input.json')).write_text(json.dumps(payload,indent=1)+'\n');draft={};error=None
        for attempt in range(4):
            try:
                retained=sorted(parts.glob(name+'-raw-*.json'))if args.recover_raw else[]
                draft=json.load(open(retained[-1]))if retained and attempt==0 else provider.generate_json_vision(SYSTEM,json.dumps(payload if error is None else{**payload,'rejected_draft':draft,'repair_requirement':error},ensure_ascii=False),images,mime='image/jpeg',timeout=180).payload
                (parts/(name+'-raw-'+str(time.time_ns())+'.json')).write_text(json.dumps(draft,indent=2)+'\n')
                assert len(draft['items'])==5,'Exactly5items'
                assert [i['question_type']for i in draft['items']]==types,types
                assert [i['points']for i in draft['items']]==points,points
                for position,i in enumerate(draft['items']):
                    # Topics come from the explicit cluster/position design,
                    # not free-text author labels. Preserve raw author output.
                    destination=slugs[0]
                    if key=='reasoning':destination=['reef-health','reef-survey','reef-invertebrates','reef-colonies-clams','regional-reef-fishes'][position]
                    elif key=='treatment'and position>=3:destination='food-webs-nutrients'
                    i['author_teaching_topic']=i.get('teaching_topic')
                    i['teaching_topic']='water_'+destination.replace('-','_')
                    assert i['science_source']in urls and set(i['science_sources'])<=set(urls),'Use exact supplied PRIMARYsourceURLs only, not rules-correction or inferred URLs'
                    assert i['teaching_topic']in payload['teaching_topics']and set(i['figures'])<=set(kinds),'Use supplied topic/figurekeys only'
                    if i['question_type']=='short_answer':assert len(i['rubric_criteria'])==3,'Exactly3independentcriteria'
                    elif i['question_type']=='single_choice':assert len(set(i['choices']))==4 and i['answer']==i['choices'][i['correct_index']],'4distinctoptions/exactkey'
                    else:float(i['answer']);assert i['tolerance']is not None,'Numeric tolerance required'
                if path.exists():(parts/(name+'-before-'+str(time.time_ns())+'.json')).write_bytes(path.read_bytes())
                path.write_text(json.dumps({'input_sha256':sha,'draft':draft},indent=2)+'\n');return name
            except Exception as exc:
                error=type(exc).__name__+': '+str(exc)
                if attempt==3:raise
                time.sleep(2)
    with ThreadPoolExecutor(max_workers=3)as pool:
        jobs={pool.submit(run,v,c):(v,c[0],c[1])for v in[1,2]for c in CLUSTERS if not args.only or args.only in f'{v}-{c[0]}-{c[1]}'}
        for job in as_completed(jobs):
            try:print(json.dumps({'completed':job.result()}),flush=True)
            except Exception as exc:print(json.dumps({'cluster':jobs[job],'error':str(exc)}),flush=True)

if __name__=='__main__':main()
