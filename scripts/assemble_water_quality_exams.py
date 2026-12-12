"""Assemble two ORIGINAL90point written papers; physical10points excluded."""
import copy,json,random
from app.services.water_quality_content import ROOT,FOLDER,datasets
from scripts.build_water_quality_exam_sections import CLUSTERS
from scripts.water_quality_photo_assets import photo
from scripts.prepare_water_quality_photos import GROUPS
from scripts.curate_water_quality_papers import curate

ALIASES={
 'banded-shrimp':['banded coral shrimp','coral banded shrimp','Stenopus hispidus'],
 'butterflyfish':['butterfly fish','butterflyfish'],
 'crown-of-thorns':['crown of thorns starfish','crown-of-thorns sea star','Acanthaster'],
 'fleshy-algae':['fleshy algae','fleshy macroalgae'],
 'grouper':['grouper','brown marbled grouper','Epinephelus fuscoguttatus'],
 'stony-coral':['hard coral','stony coral','scleractinian coral'],
 'spiny-lobster':['spiny lobster','Palinuridae','Panulirus'],
 'long-spined-urchin':['long-spined black sea urchin','long-spined sea urchin','Diadema'],
 'moray':['moray eel','moray'],
 'parrotfish':['parrotfish','parrot fish','Scarus ferrugineus'],
 'pencil-urchin':['pencil urchin','Eucidaris'],
 'sea-cucumber':['sea cucumber','Holothuria'],
 'snapper':['snapper','Lutjanus'],
 'demosponge':['demosponge','Demospongiae'],
 'sweetlips':['sweetlips','Plectorhinchus'],
 'triton':['triton','giant triton','Charonia tritonis'],
 'barramundi-cod':['barramundi cod','humpback grouper','panther grouper','Cromileptes altivelis','Chromileptes altivelis'],
 'bumphead-parrotfish':['bumphead parrotfish','green humphead parrotfish','Bolbometopon muricatum'],
 'giant-clam':['giant clam','Tridacna'],
 'humphead-wrasse':['humphead wrasse','Napoleon wrasse','Cheilinus undulatus'],
 'flamingo-tongue':['flamingo tongue snail','flamingo tongue','Cyphoma gibbosum'],
 'sea-fan':['sea fan','Gorgonia'],
 'nassau-grouper':['Nassau grouper','Epinephelus striatus'],
}

def originals(v):
    items=[];scenarios=[];tid=f'water-quality-2027-evidence-{v}'
    from app.services.water_quality_content import asset
    for category,key,slugs,kinds,points,types,focus in CLUSTERS:
        d=json.load(open(FOLDER/'exam-drafts'/f'{v}-{category}-{key}.json'))['draft'];assert len(d['items'])==5
        assert [i['points']for i in d['items']]==points and [i['question_type']for i in d['items']]==types
        figures={k:asset(k,v+1,private=True)for k in kinds};scene=tid+'-'+category+'-'+key;children=[]
        for original in d['items']:
            i=copy.deepcopy(original);i['assets']=[figures[k]for k in i['figures']]
            i.update(topic=i['teaching_topic'],kind=category+'-'+key,scenario=scene,section={'ecology':'Part I · Marine and estuary ecology','reef':'Part II · Reef organisms and ecology','monitoring':'Part III · Water monitoring'}[category],accepted=[],rubric='One point per independent requested component; accept scientifically equivalent reasoning.'if i['question_type']=='short_answer'else'Full credit for the correct selection or result.',grading_context={'figure_data':{k:datasets(v+1)[k]for k in i['figures']},'criteria':i['rubric_criteria'],'reference_sources':i['science_sources']},key_value=i['answer'],ask='evidence'if i['data_interpretation']else'concept',tiebreaker=False,estimated_seconds=65 if i['question_type']=='short_answer'else 25,spec={'original':True,'variant':v,'level':'regional','coverage':i['coverage'],'cluster_focus':focus})
            if i['question_type']!='short_answer':i['rubric_criteria']=[]
            else:i['accepted']=[i['answer']]
            children.append(i);items.append(i)
        scenarios.append({'scenario':scene,'kind':category+'-'+key,'items':[],'figure_no':None,'data':{k:datasets(v+1)[k]for k in kinds},'figures':figures})
    return items,scenarios


def main():
    selection=json.load(open(FOLDER/'photo-selection.json'));tests=[]
    for v in[1,2]:
        if not all((FOLDER/'exam-drafts'/f'{v}-{c[0]}-{c[1]}.json').exists()for c in CLUSTERS):continue
        tid=f'water-quality-2027-evidence-{v}';items,scenarios=originals(v);ids=[]
        for n,(group,p)in enumerate(selection['papers'][str(v)].items(),1):
            common=GROUPS[group][0];answer=ALIASES[group][0];scene=tid+'-photo-'+str(n);a=photo(p,private=True)
            context=' In a separate synthetic survey record, the measured fish length is 45 cm; this is stipulated exercise data, not a length inferred from the photograph.'if group in{'grouper','parrotfish'}else''
            stem='Identify the pictured organism using the most specific common-name group on the corrected 2027 Water Quality B list.'+context+' Give one name.'
            criterion='Correctly identifies '+common+'; accept the listed group name or a scientifically correct, more specific name for the pictured member of that group. A more specific member name need not be a literal synonym for the entire group.'
            if group in{'nassau-grouper','barramundi-cod','bumphead-parrotfish'}:criterion+=' The separately listed identity requires its specific name; only grouper or parrotfish is insufficient.'
            if group in{'grouper','parrotfish'}:criterion+=' The separately supplied45cm record already establishes the size qualification; the student need not repeat the length or cutoff when giving the correct common name.'
            url='https://soinc.org/sites/default/files/uploaded_files/13-REEF_INDICATOR_ORGANISMS.pdf'
            explanation='The pictured organism is in the listed '+common+' group. The event requires common-name knowledge; a scientifically correct, more specific identification of the pictured organism is also accepted. Review the matching organism-comparison lesson and the credited source photograph.'
            item={'stem':stem,'question_type':'short_answer','choices':[],'correct_index':None,'answer':answer,'accepted':ALIASES[group],'explanation':explanation,'points':1,'rubric_criteria':[criterion],'tolerance':None,'science_source':url,'science_sources':[url],'tier':'medium','data_interpretation':True,'figures':['organism'],'teaching_topic':'water_reef_identification','topic':'water_reef_identification','coaching_topic':'water_id_'+group.replace('-','_'),'kind':'reef-photo-'+str(n),'scenario':scene,'section':'Part II · Reef organisms and ecology','assets':[a],'rubric':criterion,'grading_context':{'image_source_records':{'organism':{k:p[k]for k in['source_url','description','commons_title','sha256','width','height','artist','license']}},'criteria':[criterion],'reference_sources':[url,p['source_url']]},'key_value':answer,'ask':'identification','tiebreaker':False,'estimated_seconds':25,'spec':{'original':True,'variant':v,'level':'regional','coverage':[common+' common-name identification'],'rule_group':group}}
            if group=='sea-cucumber':item['science_sources'].append('https://openstax.org/books/biology-2e/pages/28-7-superphylum-deuterostomia')
            ids.append(item);scenarios.append({'scenario':scene,'kind':item['kind'],'items':[],'figure_no':None,'data':{},'figures':{'organism':a}})
        items=[i for i in items if i['section'].startswith('Part I ·')]+ids+[i for i in items if i['kind']=='reef-reasoning']+[i for i in items if i['section'].startswith('Part III')]
        for n,i in enumerate(items,1):
            i['position']=n
            if i['question_type']=='single_choice':
                answer=i['choices'][i['correct_index']];assert answer==i['answer'];random.Random(tid+str(n)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer)
            i['tiebreaker']=n in[20,39,60]
        items=curate(items,v)
        for i in items:
            if i['question_type']=='short_answer'and i['points']==3:i['estimated_seconds']=90
        for s in scenarios:s['items']=[i['position']for i in items if i['scenario']==s['scenario']]
        assert len(items)==60 and sum(i['points']for i in items)==90
        assert all(sum(i['points']for i in items if i['section'].startswith(part))==30 for part in['Part I ·','Part II ·','Part III'])
        assert sum(i['question_type']=='short_answer'and i['points']==3 for i in items)==15
        counts={k:sum(i['question_type']==k for i in items)for k in['single_choice','numeric','short_answer']}
        instructions=('50 minutes; team of up to two. Two Class II calculators and one 8.5 × 11-inch double-sided reference sheet permitted. '
            '60 questions, 90 written points: 30 Marine and Estuary Ecology, 30 Reef Organisms and Ecology, 30 Water Monitoring. '
            '15 photo identifications earn 1 point each; 15 three-component explanations earn 3 points each; 25 choice and 5 numeric questions earn 1 point each. '
            'For photo IDs, give the most specific matching group from the identification vocabulary below. A scientifically correct, more specific name for the pictured member is also accepted; an incorrect species name is not an equivalent. Use the named Nassau/humpback grouper or bumphead parrotfish group when applicable. '
            'Charts and field records are synthetic; photos retain creator, licence and source credit. Do not infer fish length from pixels. '
            'Written explanations accept scientifically equivalent reasoning and award one point per requested component. Numeric fields score the requested result. '
            'The physical salinometer demonstration is worth 10 separate official points and is not assessed or awarded by this online paper. '
            'Tiebreakers: questions 20, 39 and 60, in that order. The server timer continues while away and locks responses at the deadline.')
        instructions+='\n\nIdentification vocabulary: '+ '; '.join(name for name,taxon in GROUPS.values())+'.'
        work=sum(i['estimated_seconds']for i in items)
        tests.append({'test_id':tid,'title':f'Water Quality B 2027: Marine and Estuary Evidence Paper {v}','duration_minutes':50,'strict_timer':True,'level':'regional','instructions':instructions,'items':items,'scenarios':scenarios,'profile':{'items':60,'total_points':90,'ecology_points':30,'reef_points':30,'monitoring_points':30,'physical_device_points_awarded_online':0,'photo_id_items':15,'written_three_component_items':15,**counts,'format_basis':'Actual official 2027 marine/estuary sample: 37 numbered main prompts plus multi-part responses and 8 photo IDs. This original uses 60 separately entered responses, including 15 photo IDs and 15 concise three-component explanations; question count is not a timing calibration. Official written weighting 30/30/30 preserved; physical 10 excluded.'},'timing_target':{'estimated_work_seconds':work,'checking_reserve_seconds':3000-work,'reading_included':True,'student_calibrated':False,'allowance_definition':'Editorial design estimate: 25 seconds per choice/numeric/photo ID, 90 per bounded three-component explanation, including reading and entry. The remaining 525 seconds are unallocated margin for checking and slower tasks, not compulsory extra work. This is not empirical student timing.'},'human_sme_approved':False})
    suite={'meta':{'generator_version':'water-quality-evidence-2027-v1','rules_path':'docs/season_2027/manual_scope/water-quality-2027-effective.md','subject':'Water Quality B','method_credit':True},'tests':tests}
    target=FOLDER/'exams.json'
    if target.exists():
        import hashlib
        h=FOLDER/'assembly-history';h.mkdir(exist_ok=True);raw=target.read_bytes();(h/(hashlib.sha256(raw).hexdigest()+'.json')).write_bytes(raw)
    target.write_text(json.dumps(suite,indent=1)+'\n');print(json.dumps({'papers':len(tests),'items':[len(t['items'])for t in tests]}))

if __name__=='__main__':main()
