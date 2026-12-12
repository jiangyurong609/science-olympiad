"""Repair unpublished mechanism visuals and exact source support; retain every prior plan."""
import copy,hashlib,json,time
from app.services.heredity_content import ROOT,FOLDER,asset as core_asset
from app.services.heredity_extensions import asset as learning_asset

def main():
 path=FOLDER/'course.json';plan=json.loads(path.read_text());before=copy.deepcopy(plan)
 by={l['slug'].removeprefix('heredity-core-2027-'):l for l in plan['lessons']}
 # Refresh figure descriptors from the current renderer. The old public files
 # are retained privately until all plan references have been migrated.
 for lesson in plan['lessons']:
  for block in lesson['blocks']:
   for n,old in enumerate(block.get('images',[])):
    kind=old['file'].split('/')[-1].split('-')[1]
    block['images'][n]=core_asset(kind,1)
 l=by['crosses'];photo=learning_asset('monohybrid')
 for block in l['blocks']:
  if block.get('images'):block['images']=[photo]
 checks=[b for b in l['blocks']if b['type']=='checkpoint']
 checks[0].update(question='Under complete dominance, an Aa × Aa cross produces an unaffected offspring for a fully penetrant recessive trait. Conditional on that offspring being unaffected, what is the probability it is Aa?',choices=['1/4','1/2','2/3','3/4'],correct_index=2,explanation='Exclude the affected aa outcome. The remaining equally likely gamete pairs are AA, Aa and aA; two of the three are heterozygous, so P(Aa | unaffected)=2/3.')
 checks[2].update(question='An unknown dominant-phenotype parent is crossed with aa. Eight independently produced offspring are all dominant. If the unknown parent is Aa, what is the probability of this observation, and what can the observation establish?',choices=['1/256; it supports AA over Aa under the model but does not prove AA','1/8; it proves AA','1/2; every offspring is the same single trial','0; an Aa parent must produce both phenotypes in every finite sample'],correct_index=0,explanation='Under Aa × aa, each offspring has a 1/2 chance of the dominant phenotype. P(all eight | Aa)=(1/2)^8=1/256. This likelihood is not P(Aa | all eight), and a possible finite result cannot logically exclude Aa.')
 l['blocks'][3]={'type':'worked_example','heading':'Follow the reasoning','prompt':'Two unaffected Aa carriers for a fully penetrant autosomal recessive trait have an unaffected child. Assuming sex is independent of the locus and either sex has probability 1/2, what is the probability that this child is both a carrier and male? Condition on the given unaffected status.','steps':['Aa × Aa gives AA, Aa, aA and aa as equally likely gamete pairings.','The child is already known to be unaffected, so remove aa. Two of the three remaining pairings are carriers: P(Aa | unaffected)=2/3.','Multiply the conditional carrier probability by the independent sex probability: (2/3)(1/2)=1/3.','This is conditional on an unaffected child. Before observing phenotype, P(carrier and male)=(1/2)(1/2)=1/4; different information gives a different denominator.']}
 l=by['population'];l['blocks'][3]['steps'][-1]='The counts are exactly compatible with Hardy–Weinberg expectations for these data. They do not establish equilibrium or prove the assumptions; a formal statistical comparison would also require an explicit test and decision rule.'
 l=by['linkage']
 for block in l['blocks']:
  if block['type']=='steps'and block['heading'].startswith('Written'):
   block['steps'][2]['detail']='RF=(205+195)/1000 × 100%=40%. Under the usual no-viability-bias test-cross model, these observations support linkage; a formal comparison with 50% would be needed to assess statistical significance.'
  if block['type']=='checkpoint':block['explanation']=block['explanation'].replace('so they are parental and establish AB / ab phase','so they are taken as parental under the usual test-cross assumptions, supporting AB / ab phase')
 l=by['uv-repair']
 for b in l['blocks']:
  if b['type']=='checkpoint':b['question']=b['question'].replace('A UV-exposed human DNA sample','A UV-exposed human cell')
 l['blocks'][1]['cards'][0]['body']='Using WHO wavelength boundaries, UVA spans 315–400 nm and UVB 280–315 nm. UVA generally penetrates farther into skin. UVB efficiently generates cyclobutane pyrimidine dimers (CPDs) and 6–4 photoproducts. UVA can also produce CPDs and can cause oxidative damage through photosensitized reactions. Lesion yields depend on exposure and biological context: neither band has one exclusive damage mechanism, and CPDs can exceed oxidative lesions after UVA exposure.'
 sources=ROOT/'data/review/academic-expansion-2027/scientific-sources';index=json.loads((sources/'index.json').read_text())
 for match in ['who.int/news-room/questions-and-answers/item/radiation-ultraviolet','EXT_ID:25370518','EXT_ID:20237685']:
  url=next(u for u,r in index.items()if match in u and r.get('usable'));l['citations'].append({'url':url,'title':index[url]['title']})
 l['author_limitations']=['Educational mechanisms and schematic models; this lesson is not a clinical diagnosis or individual risk assessment.']
 l=by['trp'];l['blocks'][1]['cards'][4]={'title':'Synchronize transcription and translation','body':'An initial 1:2 leader-RNA pause structure helps the first ribosome catch up with RNA polymerase. Leader translation disrupts that structure. The later choice between 2:3 and 3:4 depends on ribosome position and charged tRNA-Trp availability. Region 3 cannot simultaneously pair with regions 2 and 4. These are E. coli mechanisms; other bacterial trp systems can use different regulators.'}
 checks=[b for b in l['blocks']if b['type']=='checkpoint'];checks[2].update(question='In the E. coli trp leader, why does formation of the 2:3 antiterminator prevent the usual 3:4 intrinsic terminator?',choices=['Both structures require region 3, which cannot base-pair with regions 2 and 4 simultaneously','The 2:3 structure converts DNA into a protein repressor','Region 2 removes every tryptophan codon from the DNA','The 3:4 structure requires a different genetic code'],correct_index=0,explanation='The structures compete for the same region 3 RNA sequence. When region 3 pairs with region 2, it is unavailable for the 3:4 termination hairpin; read-through is favored for transcripts that have initiated.')
 l=by['sanger'];checks=[b for b in l['blocks']if b['type']=='checkpoint']
 checks[0]['question']='A ddTTP-terminated product extends 14 nucleotides beyond the common sequencing primer. What can be concluded about the 14th newly added nucleotide?'
 checks[1].update(question='A separate sequencing read has bands in shortest-to-longest order +ddG, +ddA, +ddC, +ddT. What are the newly synthesized strand and its template when each is written 5′→3′?',choices=['New: GACT; template: AGTC','New: GACT; template: CTGA','New: TCAG; template: AGTC','New: AGTC; template: GACT'],correct_index=0,explanation='Read shortest to longest to obtain new 5′-GACT-3′. Its antiparallel template is 3′-CTGA-5′, which is 5′-AGTC-3′ when rewritten in the requested direction. The two directed sequences are reverse complements.')
 for key in ['nonmendelian','linkage','uv-repair','lac','trp','sanger']:
  lesson=by[key];photo=learning_asset(key);lesson['blocks'].insert(2,{'type':'image_gallery','heading':'Inspect the mechanism','body':'Original learning schematic. Follow the labels and assumptions; conceptual spacing is not molecular scale.','images':[photo]})
 # Bind all actual scientific text used by the independent keyed verifier.
 for lesson in plan['lessons']:
  bindings=[]
  for c in lesson['citations']:
   r=index[c['url']];content=(sources/r['text_file']).read_text();bindings.append({'url':c['url'],'title':r['title'],'source_sha256':r['sha256'],'text_file':r['text_file'],'text_sha256':hashlib.sha256(content.encode()).hexdigest()})
  lesson['scientific_source_support']=bindings
 folder=FOLDER/'course-repair';folder.mkdir(exist_ok=True);(folder/f'visuals-{time.time_ns()}.json').write_text(json.dumps({'before':before,'after':plan,'reason':'First-review mechanism, source, probability and sequence-direction repairs. No review verdict changed.'},indent=2)+'\n');path.write_text(json.dumps(plan,indent=1)+'\n')

if __name__=='__main__':main()
