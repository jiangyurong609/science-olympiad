"""Bind exact open-licensed reef stimuli; does not confer scientific approval."""
import base64,hashlib,json,shutil
from app.services.water_quality_content import ROOT,FOLDER
from scripts.prepare_water_quality_photos import GROUPS
from scripts.review_water_quality_photo_assets import bind

COURSE_GROUPS={
 'reef-grazers':['fleshy-algae','long-spined-urchin','pencil-urchin','parrotfish','bumphead-parrotfish'],
 'reef-fishes':['butterflyfish','grouper','moray','snapper','sweetlips'],
 'regional-reef-fishes':['barramundi-cod','humphead-wrasse','nassau-grouper'],
 'reef-invertebrates':['banded-shrimp','crown-of-thorns','spiny-lobster','sea-cucumber','triton'],
 'reef-colonies-clams':['stony-coral','demosponge','giant-clam','sea-fan','flamingo-tongue'],
}
NOTES={
 'fleshy-algae':'A fleshy macroalgal growth form; the competition group includes red, green and brown examples.',
 'barramundi-cod':'Teaching comparison: juvenile and adult body proportions and patterns differ.',
 'sweetlips':'Juvenile and adult patterns can differ; compare body shape and thick lips as well as color.',
 'flamingo-tongue':'The spotted tissue is the mantle over the shell; this is not a permanent painted shell pattern.',
 'grouper':'A representative grouper; this photo supplies no fish length. A field measurement is required for the >30 cm survey category.',
 'parrotfish':'A representative parrotfish; this photo supplies no fish length. A field measurement is required for the >20 cm survey category.',
 'stony-coral':'A hard-coral growth form; both branching and massive colonies occur.',
 'crown-of-thorns':'A whole-animal teaching example of the Indo-Pacific crown-of-thorns complex; no molecular species distinction is required.',
}

def photo(record,*,private=False):
    raw=(ROOT/record['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==record['sha256']
    _,facts=bind(record);group=record['rule_group'];ext='.png'if raw.startswith(b'\x89PNG')else'.jpg'
    target=ROOT/'app/static/media/water-quality-2027'/(record['sha256'][:24]+ext)
    if not private:target.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(ROOT/record['file'],target)
    caption='Reef organism photograph'if private else GROUPS[group][0]
    note='No physical scale is supplied.'if private else NOTES.get(group,'Teaching example; compare visible traits and the source context.')
    if not private and group=='fleshy-algae'and'Sargassum'in record['commons_title']:note='Sargassum is a brown macroalga. For the cited Reef Check indicator survey, natural seasonal Sargassum is excluded from the fleshy-seaweed substrate category; this recognition example is not a nutrient-pollution diagnosis.'
    return {'file':record['file']if private else str(target.relative_to(ROOT)),
            'url':('data:image/'+('png'if ext=='.png'else'jpeg')+';base64,'+base64.b64encode(raw).decode())if private else'/static/media/water-quality-2027/'+target.name,
            'sha256':record['sha256'],'width':record['width'],'height':record['height'],
            'content_type':'image/png'if ext=='.png'else'image/jpeg','kind':'photo','purpose':'question'if private else'note',
            'label':caption,'alt':caption,'note':note,
            'attribution':record['artist']+' · '+record['license'],'attribution_url':record['source_url'],
            'license':record['license'],'license_url':facts['rights_statement_url']}


def course_photos():
    selection=json.load(open(FOLDER/'photo-selection.json'))
    result={slug:[photo(p)for group in groups for p in selection['course'][group]]for slug,groups in COURSE_GROUPS.items()}
    (FOLDER/'photos.json').write_text(json.dumps(result,indent=2)+'\n');return result


def require_photos(*,course=False,paper=None):
    selection=json.load(open(FOLDER/'photo-selection.json'))
    report=json.load(open(FOLDER/'photo-review/single-image-review.json'))['checks']
    entries=[{**p,'role':'course'}for group in selection['course'].values()for p in group]if course else[{**p,'role':'exam-'+paper}for p in selection['papers'][paper].values()]
    for record in entries:
        _,facts=bind(record);review=report[record['sha256']]
        assert review.get('passed')is True and review['record']==record,('Failed or stale photo review',record['rule_group'],record['role'])
        assert review['verified_facts']==facts
        assert not review['review'].get('errors')and all(review['review'].get(k)is True for k in ['identity_supported','diagnostic_visibility_sufficient','role_appropriate','licence_metadata_adequate'])
    return entries

if __name__=='__main__':print(json.dumps({'draft_photos':sum(map(len,course_photos().values())),'publication_approved':False}))
