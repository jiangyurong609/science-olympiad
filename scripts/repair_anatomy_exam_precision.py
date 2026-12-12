"""Adjudicated key, stimulus, criterion and multi-source repairs before publication."""
import copy,json,time
from scripts.build_anatomy_course import FOLDER,CACHE,digest

def main():
 index=json.load(open(CACHE/'index.json'));history=FOLDER/'exam-repair';changes={}
 def get(v,kind,pos):
  key=(v,kind)
  if key not in changes:
   path=FOLDER/'exam-drafts'/f'{v}-{kind}.json';saved=json.load(open(path));changes[key]=(path,saved,copy.deepcopy(saved))
  return changes[key][1]['draft']['items'][(pos-1)%10]
 def sources(i,*urls):
  allurls=list(dict.fromkeys([i['science_source'],*i.get('science_sources',[]),*urls]))
  assert all(index[u].get('usable')and index[u].get('status')==200 for u in allurls)
  i['science_sources']=allurls
 book='https://openstax.org/books/anatomy-and-physiology-2e/pages/'
 nh='https://www.nhlbi.nih.gov/health/';graves='https://www.niddk.nih.gov/health-information/endocrine-diseases/graves-disease';hashimoto='https://www.niddk.nih.gov/health-information/endocrine-diseases/hashimotos-disease';arthus='https://meshb.nlm.nih.gov/record/ui?ui=D001183';serum='https://medlineplus.gov/ency/article/000820.htm'
 for v,kind,pos,urls in[
  (1,'airway',10,[nh+'pneumonia',nh+'copd']),
  (1,'spiro',17,[nh+'asthma']),(1,'spiro',19,[nh+'copd']),
  (2,'spiro',20,[nh+'asthma',nh+'copd',nh+'sleep-apnea']),
  (1,'immune',69,['https://www.niams.nih.gov/health-topics/rheumatoid-arthritis','https://medlineplus.gov/multiplesclerosis.html']),
  (1,'disorders',85,['https://www.nhs.uk/conditions/hives/']),
  (1,'disorders',86,[arthus]),(1,'disorders',87,[arthus,serum]),
  (1,'disorders',89,[graves]),(1,'disorders',90,[graves,hashimoto]),
  (2,'memory',79,['https://medlineplus.gov/genetics/condition/common-variable-immune-deficiency/']),
  (2,'disorders',86,[arthus]),(2,'disorders',89,[arthus,serum]),(2,'disorders',90,[graves,hashimoto]),
 ]:sources(get(v,kind,pos),*urls)
 i=get(1,'immune',61);i['stem']=i['stem'].replace('A harmless tracer injected into the bloodstream is detected by an immune organ.','A harmless antigen-labelled tracer is present in the bloodstream.');i['stem']=i['stem'].replace('detected by','best positioned to be sampled by')
 i=get(1,'immune',67);i['stem']=i['stem'].replace('other complement fragments are present in the surrounding fluid','other soluble complement fragments with experimentally demonstrated chemotactic activity are present in the surrounding fluid')
 i=get(1,'immune',68);i['stem']='Use the supplied table labelled A–E. An antigen-labelled tracer is observed first in lymph draining an injured forearm and later in circulating blood. Identify the labelled organ best positioned to sample each fluid, and explain the fluid route supporting the order. The observations do not establish how much antigen either organ retains.'
 i=get(1,'immune',69);i['stem']+=' Match the two records to the regional rule-listed disorders rheumatoid arthritis and multiple sclerosis; use these as educational mechanism comparisons, not unique patient diagnoses.'
 i=get(1,'disorders',87);i['stem']=i['stem'].replace('localized reaction represented by Record A','localized immune-complex injection-site reaction described here as the comparison case');i['rubric_criteria']=['Identifies the foreign-protein-associated systemic immune-complex condition as serum sickness.','Explains that circulating complexes produce multi-site inflammation, in contrast with localized immune-complex inflammation at the comparison injection site.'];i['answer']=i['answer'].replace('Record A','the comparison injection-site case')
 i=get(1,'disorders',89);i['rubric_criteria'][0]='Correctly identifies Case 1 as myasthenia gravis and Case 2 as Graves disease.'
 i=get(1,'disorders',90);i['rubric_criteria'][0]='Correctly identifies Record 1 as Hashimoto thyroiditis and Record 2 as Graves disease.'
 i=get(2,'airway',1);i['stem']='Use the supplied respiratory-tree figure. For this question, label D is the trachea, C is a main bronchus, B is a terminal bronchiole and A is an alveolar cluster. Which labelled region is unambiguously part of the respiratory zone rather than the conducting zone?';i['answer']='A';i['correct_index']=i['choices'].index('A');i['explanation']='A labels an alveolar cluster, part of the respiratory zone. The trachea, main bronchus and terminal bronchiole are conducting structures. Respiratory bronchioles begin the respiratory zone but are not separately labelled in this simplified diagram.'
 i=get(2,'spiro',20);i['stem']=i['stem'].replace('damaged, less elastic airways and difficult expiration','destruction of alveolar walls, reduced elastic recoil and difficult expiration');i['answer']=i['answer'].replace('Case B represents COPD','Case B represents emphysema within COPD');i['rubric_criteria'][0]='Identifies Case A as asthma and explains episodic airway narrowing/increased resistance; identifies Case B as emphysema (or COPD with the emphysema mechanism) and explains alveolar-wall loss and reduced elastic recoil.'
 i=get(2,'gas',27)
 for field in['answer','explanation']:i[field]=i[field].replace('14.31','14.2978')
 i=get(2,'gas',29);i['stem']=i['stem'].replace('hemoglobin binding and oxygen delivery','hemoglobin binding and relative readiness to unload oxygen');i['stem']+=' State why this single-PO2 comparison alone does not quantify net oxygen delivery.';i['answer']+=' Actual delivery or total unloading also depends on arterial loading, hemoglobin concentration, blood flow and conditions along the circulation.';i['rubric_criteria'][1]="Connects Curve B's lower saturation with lower affinity/readiness to unload, while stating that a single-PO2 comparison does not establish actual net delivery without loading, hemoglobin or circulation information."
 i=get(2,'digestive',40);i['stem']=i['stem'].replace('the small-intestinal region immediately before it','the small-intestinal region earlier along the route')
 i=get(2,'linings',49);i['stem']='During a prolonged episode of diarrhea, intestinal contents move unusually quickly and stools contain excess water. Explain one consequence for fluid/electrolyte balance and one separate consequence for nutrient absorption, giving the mechanism for each.'
 i=get(2,'memory',79);i['stem']=i['stem'].replace('an acquired viral infection in which CD4-positive helper-T-cell function progressively declines','a confirmed HIV infection in which CD4-positive helper-T-cell function progressively declines');i['answer']=i['answer'].replace('HIV infection progressing to AIDS','HIV infection; the supplied profile alone does not establish the AIDS stage');i['rubric_criteria'][0]='Identifies Profile A as HIV infection (do not require an AIDS-stage diagnosis) and Profile B as CVID, distinguishing acquired helper-T-cell impairment from inadequate antibody production despite B-cell presence.'
 i=get(2,'disorders',89);i['stem']=i['stem'].replace('In a separate case, soluble antigens','Ten days after administration of a foreign antiserum protein in a separate synthetic case, soluble antigens');i['stem']+=' Contrast its distribution with a localized Arthus reaction at an injection site.'
 for (v,kind),(path,saved,before)in changes.items():
  saved['precision_revision']='anatomy-evidence-precision-v1';saved['repair_sha256']=digest(saved['draft']);(history/(f'{v}-{kind}-'+str(time.time_ns())+'-precision-before.json')).write_text(json.dumps(before,indent=2)+'\n');path.write_text(json.dumps(saved,indent=2)+'\n');print(v,kind)

if __name__=='__main__':main()
