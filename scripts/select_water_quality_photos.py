"""Record deliberate candidate selection; this is NOT image or key approval."""
import copy,hashlib,json
from app.services.water_quality_content import ROOT,FOLDER

COURSE={
 'banded-shrimp':[('banded-shrimp',1)],'butterflyfish':[('butterflyfish',2)],
 'crown-of-thorns':[('cots-whole',2)],
 'fleshy-algae':[('fleshy-algae',1),('algae-green',6),('algae-red',2)],
 'grouper':[('grouper',3)],'stony-coral':[('stony-coral',1),('coral-massive',2)],
 'spiny-lobster':[('spiny-lobster',1)],'long-spined-urchin':[('long-spined-urchin',1)],
 'moray':[('moray',1)],'parrotfish':[('parrotfish-whole',1)],'pencil-urchin':[('pencil-urchin',1)],
 'sea-cucumber':[('sea-cucumber-field',1),('sea-cucumber',1)],
 'snapper':[('snapper',1)],'demosponge':[('demosponge',1)],
 'sweetlips':[('sweetlips',1),('sweetlips',3)],
 'triton':[('triton',1),('triton-additional',1)],
 'barramundi-cod':[('barramundi-cod',1),('barramundi-cod',2)],
 'bumphead-parrotfish':[('bumphead-parrotfish',3)],'giant-clam':[('giant-clam',1)],
 'humphead-wrasse':[('humphead-wrasse',2)],'flamingo-tongue':[('flamingo-tongue',1)],
 'sea-fan':[('sea-fan',1)],'nassau-grouper':[('nassau-sideview',1)],
}
PAPERS={
 1:{'butterflyfish':('butterflyfish',1),'stony-coral':('coral-massive',3),
    'long-spined-urchin':('long-spined-urchin',2),'parrotfish':('parrotfish-whole',2),
    'demosponge':('demosponge',2),'giant-clam':('giant-clam',2),'humphead-wrasse':('humphead-wrasse',1),
    'banded-shrimp':('banded-shrimp',2),'crown-of-thorns':('cots-whole',1),
    'grouper':('grouper-clear',2),'spiny-lobster':('spiny-lobster-field',1),
    'snapper':('snapper-field',1),'sweetlips':('sweetlips',2),'sea-fan':('sea-fan',2),
    'nassau-grouper':('nassau-grouper',3)},
 2:{'butterflyfish':('butterflyfish',3),'stony-coral':('stony-coral',3),
    'long-spined-urchin':('long-spined-urchin',3),'parrotfish':('parrotfish-whole',3),
    'demosponge':('demosponge',3),'giant-clam':('giant-clam',3),'humphead-wrasse':('humphead-wrasse',3),
    'fleshy-algae':('algae-green',7),'moray':('moray-field',3),'pencil-urchin':('pencil-urchin',2),
    'sea-cucumber':('sea-cucumber-field',2),'triton':('triton-additional',2),
    'barramundi-cod':('barramundi-cod',3),'bumphead-parrotfish':('bumphead-additional',4),
    'flamingo-tongue':('flamingo-tongue',2)},
}


def candidate(group,index,rule_group):
    path=FOLDER/'photo-candidates'/(group+'.json');entry=copy.deepcopy(json.load(open(path))['candidates'][index-1])
    assert hashlib.sha256((ROOT/entry['file']).read_bytes()).hexdigest()==entry['sha256']
    entry.update(rule_group=rule_group,candidate_record=str(path.relative_to(ROOT)),candidate_index=index,
                 selection_status='selected_for_independent_review_not_publication')
    return entry


def main():
    from scripts.prepare_water_quality_photos import GROUPS
    assert set(COURSE)==set(GROUPS)and len(COURSE)==23
    assert all(len(p)==15 for p in PAPERS.values())and set().union(*map(set,PAPERS.values()))==set(GROUPS)
    course={g:[candidate(source,index,g)for source,index in refs]for g,refs in COURSE.items()}
    papers={str(n):{g:candidate(source,index,g)for g,(source,index)in mapping.items()}for n,mapping in PAPERS.items()}
    all_entries=[e for group in course.values()for e in group]+[e for paper in papers.values()for e in paper.values()]
    assert len({e['sha256']for e in all_entries})==len(all_entries),'Do not reuse a training image as an exam stimulus'
    assert len({e['commons_original_sha1']for e in all_entries})==len(all_entries)
    plan={'course':course,'papers':papers,'publication_approved':False,
          'required':'Independent pixel-aware science, diagnostic visibility, embedded-label and permission reviews of every selected file. Cropped duplicate relationships need visual checks, not just different hashes.',
          'fish_size_policy':'Where a size threshold is scored, supply a clearly synthetic survey measurement. Do not infer an actual photographed fish length without a scale.',
          'common_name_policy':'Use corrected rule common names; request the most specific listed name where generic grouper/parrotfish also includes a specifically listed organism.',
          'proof_boundary':'Selection is editorial preparation, not human SME approval or scientific verification.'}
    path=FOLDER/'photo-selection.json'
    if path.exists():
        history=FOLDER/'photo-review/history';history.mkdir(exist_ok=True,parents=True);raw=path.read_bytes();(history/('selection-'+hashlib.sha256(raw).hexdigest()+'.json')).write_bytes(raw)
    path.write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps({'course_photos':sum(map(len,course.values())),'exam_photos':[len(p)for p in papers.values()],'rule_groups':23,'publication_approved':False}))


if __name__=='__main__':main()
