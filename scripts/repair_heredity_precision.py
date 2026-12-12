"""Retain and correct concrete unpublished course defects; never change review verdicts."""
import copy,json,time
from pathlib import Path
from app.services.heredity_content import FOLDER

def main():
    path=FOLDER/'course.json';plan=json.loads(path.read_text());before=copy.deepcopy(plan);by={l['slug'].removeprefix('heredity-core-2027-'):l for l in plan['lessons']}
    l=by['crosses'];cards=l['blocks'][1]['cards']
    cards[1]['body']='Independent assortment means separation of alleles at one locus is independent of separation at another during meiosis. For unlinked loci (or loci sufficiently far apart that linkage can be neglected), AaBb produces AB, Ab, aB and ab gametes at 1/4 each. List each parent’s gametes and combine one from each parent. A gamete carries one allele at a locus; it is not Aa. These probabilities are expectations, not guaranteed counts in a small family.'
    cards[2]['body']='Use the product rule for independent requirements: P(A and B)=P(A)P(B). Sum mutually exclusive routes; use 1−P(A) for a complement. In Aa × Aa, P(aa)=1/4. Conditional probability restricts the possibilities: among unaffected offspring of Aa × Aa under complete dominance, AA, Aa and aA remain equally likely, so the probability of a carrier is 2/3, not 1/2. State what observation you condition on before counting.'
    cards[3]={'title':'Use an informative tester','body':'To investigate an unknown dominant-phenotype genotype, cross A_ with aa. AA × aa gives only Aa dominant offspring; Aa × aa gives each offspring a 1/2 chance of Aa and a 1/2 chance of aa. One recessive offspring excludes AA under the stated no-new-variant model. All dominant offspring support AA, but finite observations cannot exclude Aa with certainty.'}
    l=by['dihybrid'];l['blocks'][0]['body']=l['blocks'][0]['body'].replace('test whether observed offspring fit independent assortment','compare observed offspring with independent-assortment expectations')
    l['blocks'][1]['cards'][3]['body']='The supplied observations are 91 A_B_, 33 A_bb, 28 aaB_ and 8 aabb, for N=160. Expected counts under 9:3:3:1 are 90, 30, 30 and 10. Observed counts need not match exactly because offspring are sampled. These observations are compatible with modest sampling variation; they do not prove independent assortment. A formal rejection decision would additionally require a specified statistical test and decision rule. Do not identify a unique cause from a deviation alone.'
    l['blocks'][3]['steps'][1]='For A_bb, the A-locus cross Aa × Aa gives P(A_)=3/4. At the B locus, Bb × bb gives P(bb)=1/2: the second parent always provides b, while the first provides b half the time.'
    l['blocks'][3]['steps'][2]='Multiply the independent locus probabilities: P(A_bb)=(3/4)(1/2)=3/8.'
    l=by['division'];l['blocks'][3]['steps'][2]='After meiosis I, each daughter cell has n=3 chromosomes and 6 total chromatids: each of the three chromosomes still contains two joined sister chromatids.'
    l['blocks'][3]['steps'][3]='After meiosis II, each final gamete has n=3 chromosomes and 3 total chromatids: one chromatid per chromosome. There was no second S phase.'
    l['blocks'][3]['steps'][4]='Distinguish counts per cell from counts per chromosome: after meiosis I, 3 chromosomes/6 chromatids per cell; after meiosis II, 3 chromosomes/3 chromatids per gamete.'
    for b in l['blocks']:
        if b['type']=='checkpoint'and '46 chromosomes'in b['question']:b['question']=b['question'].replace('46 chromosomes','47 chromosomes')
    l=by['replication']
    for b in l['blocks']:
        if b['type']=='property_cards':
            for c in b['cards']:c['body']=c['body'].replace('On the leading template,','On the template supporting leading-strand synthesis,').replace('lagging template,','template supporting lagging-strand synthesis,')
    l['blocks'][4]['body']=l['blocks'][4]['body'].replace('Identify the leading-template strand','Identify the template supporting leading-strand synthesis')
    l['blocks'][5]['steps']=[{'label':str(i+1),'detail':v}for i,v in enumerate([
        'The upper parental template supports continuous leading-strand synthesis: read from right to left, it runs 3′→5′, matching the leftward-moving fork.',
        'The nascent leading strand is 5′-TAAGGTC-3′ when written in its leftward synthesis direction. Aligned left-to-right beneath the upper template, it is 3′-CTGGAAT-5′.',
        'The lower template supports lagging-strand synthesis: its fragments grow rightward, away from this leftward-moving fork.',
        'The lagging side requires repeated RNA primers, 5′→3′ Okazaki-fragment synthesis, primer replacement and ligase joining.',
        'DNA polymerase always extends an existing 3′ OH and synthesizes 5′→3′; changing the diagram direction never reverses that chemical rule.'])]
    folder=FOLDER/'course-repair';folder.mkdir(exist_ok=True)
    (folder/f'precision-{time.time_ns()}.json').write_text(json.dumps({'before':before,'after':plan,'reason':'Concrete first-review probability, chromosome-count, finite-sample and fork-direction defects; no verdict override.'},indent=2)+'\n')
    path.write_text(json.dumps(plan,indent=1)+'\n')

if __name__=='__main__':main()
