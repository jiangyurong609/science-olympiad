"""Acquire open-licensed reef-photo candidates, privately and without approval.

The Commons API explicitly requests an identifying User-Agent; use the actual
project URL and respect maxlag/rate responses. No login or browser is required.
Every downloaded candidate still needs scientific, image and permission review.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import quote, urlsplit
import httpx
from bs4 import BeautifulSoup
from PIL import Image
from app.services.water_quality_content import FOLDER

AGENT='FieldstoneScienceOlympiad/1.0 (+https://science-olympiad.com; educational-content-audit)'
GROUPS={
 'banded-shrimp':('Banded coral shrimp','Stenopus hispidus'),
 'butterflyfish':('Butterfly fish','Chaetodon'),
 'crown-of-thorns':('Crown of thorns starfish','Acanthaster planci'),
 'fleshy-algae':('Fleshy algae','Sargassum underwater algae'),
 'grouper':('Grouper >30 cm','Epinephelus fuscoguttatus'),
 'stony-coral':('Hard/Stony corals','Acropora coral'),
 'spiny-lobster':('Spiny lobsters','Panulirus argus'),
 'long-spined-urchin':('Long-spined black sea urchins','Diadema antillarum'),
 'moray':('Moray eel','Gymnothorax funebris'),
 'parrotfish':('Parrotfish >20 cm','Sparisoma viride'),
 'pencil-urchin':('Pencil urchins','Eucidaris tribuloides'),
 'sea-cucumber':('Sea Cucumber','Holothuria atra'),
 'snapper':('Snapper','Lutjanus griseus'),
 'demosponge':('Demosponges','Aplysina fistularis'),
 'sweetlips':('Sweetlips','Plectorhinchus chaetodonoides'),
 'triton':('Triton','Charonia tritonis'),
 'barramundi-cod':('Barramundi cod / Humpback grouper','Cromileptes altivelis'),
 'bumphead-parrotfish':('Bumphead parrotfish','Bolbometopon muricatum'),
 'giant-clam':('Giant clams','Tridacna maxima'),
 'humphead-wrasse':('Humphead wrasse','Cheilinus undulatus'),
 'flamingo-tongue':('Flamingo Tongue Snail','Cyphoma gibbosum'),
 'sea-fan':('Gorgonia / Sea Fans','Gorgonia ventalina'),
 'nassau-grouper':('Nassau grouper','Epinephelus striatus'),
}
EXTRA_GROUPS={
 'algae-green':('Fleshy algae: green example','Caulerpa'),
 'algae-red':('Fleshy algae: red example','Gracilaria'),
 'coral-massive':('Hard/Stony corals: massive form','Porites lutea'),
 'grouper-clear':('Grouper >30 cm','Epinephelus fuscoguttatus'),
 'cots-whole':('Crown of thorns starfish','Acanthaster'),
 'spiny-lobster-field':('Spiny lobsters','Panulirus argus'),
 'moray-field':('Moray eel','Gymnothorax moringa'),
 'sea-cucumber-field':('Sea Cucumber','Holothuria edulis'),
 'snapper-field':('Snapper','Lutjanus synagris'),
 'triton-additional':('Triton','Charonia tritonis'),
 'nassau-additional':('Nassau grouper','Epinephelus striatus'),
 'nassau-sideview':('Nassau grouper','Nassau grouper underwater'),
 'bumphead-additional':('Bumphead parrotfish','Bolbometopon muricatum'),
 'bumphead-school':('Bumphead parrotfish','Bolbometopon muricatum school'),
 'parrotfish-whole':('Parrotfish >20 cm','Scarus ferrugineus'),
 'algae-brown':('Fleshy algae: brown example','Sargassum underwater'),
 'pencil-whole':('Pencil urchins','Eucidaris metularia'),
}


def clean(value):
    value=value or''
    return BeautifulSoup(value,'html.parser').get_text(' ',strip=True)if'<'in value else value.strip()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--only');parser.add_argument('--limit',type=int,default=3);parser.add_argument('--extra',action='store_true');parser.add_argument('--append',action='store_true');args=parser.parse_args()
    out=FOLDER/'photo-candidates';out.mkdir(exist_ok=True,parents=True)
    seen={c['commons_original_sha1']for path in out.glob('*.json')if not path.name.endswith(('commons-response.json','request-error.json'))for c in json.loads(path.read_text()).get('candidates',[])}
    with httpx.Client(headers={'User-Agent':AGENT},timeout=45,follow_redirects=True)as client:
        for group,(common,taxon)in (EXTRA_GROUPS if args.extra else GROUPS).items():
            if args.only and args.only not in group:continue
            record=out/(group+'.json')
            prior=[]
            if record.exists():
                prior=json.loads(record.read_text()).get('candidates',[])
                if prior and not args.append:continue
                history=out/'history';history.mkdir(exist_ok=True)
                (history/(group+'-prior-'+str(time.time_ns())+'.json')).write_bytes(record.read_bytes())
            cache=out/(group+'-commons-response.json')
            if cache.exists():body=json.loads(cache.read_text())
            else:
                response=client.get('https://commons.wikimedia.org/w/api.php',params={
                'action':'query','format':'json','maxlag':5,'uselang':'en',
                'generator':'search','gsrsearch':taxon+' filetype:bitmap',
                'gsrnamespace':6,'gsrlimit':10,'prop':'imageinfo',
                'iiprop':'url|size|extmetadata|sha1','iiurlwidth':1200})
                if response.status_code in[403,429,503]:
                    (out/(group+'-request-error.json')).write_text(json.dumps({'url':str(response.url),'status':response.status_code,'body':response.text[:1000]},indent=2)+'\n')
                    response.raise_for_status()
                response.raise_for_status();body=response.json()
            raw=json.dumps(body,sort_keys=True).encode();request_sha=hashlib.sha256(raw).hexdigest()
            (out/(group+'-commons-response.json')).write_bytes(raw)
            if body.get('error'):raise RuntimeError(body['error'])
            candidates=[]
            for page in body.get('query',{}).get('pages',{}).values():
                if not page.get('imageinfo'):continue
                info=page['imageinfo'][0];meta=info.get('extmetadata',{});license=clean(meta.get('LicenseShortName',{}).get('value'))
                if info['sha1']in seen:continue
                allowed=license in['CC0','Public domain']or license.startswith(('CC BY ','CC BY-SA '))
                if not allowed or min(info['width'],info['height'])<400:continue
                if not urlsplit(info['url']).path.lower().endswith(('.jpg','.jpeg','.png')):continue
                searchable=(page['title']+' '+clean(meta.get('ImageDescription',{}).get('value'))).lower()
                penalty=5 if any(word in searchable for word in ['preserved_specimen','illustration','drawing','larva','distribution map','range map','engraving','haeckel'])else 0
                if taxon.split()[0].lower()not in page['title'].lower():penalty+=3
                candidates.append((penalty+(0 if license in['CC0','Public domain']else 1 if license.startswith('CC BY ')else 2),page,info,meta,license))
            selected=[]
            for _,page,info,meta,license in sorted(candidates,key=lambda x:x[0]):
                url=info.get('thumburl')or info['url'];image=client.get(url);image.raise_for_status()
                if not image.headers.get('content-type','').startswith('image/'):continue
                sha=hashlib.sha256(image.content).hexdigest();extension='.png'if image.content.startswith(b'\x89PNG')else'.jpg';path=out/(group+'-'+sha[:16]+extension);path.write_bytes(image.content)
                with Image.open(path)as pixels:width,height=pixels.size
                selected.append({'group':group,'rule_common_name':common,'search_taxon':taxon,'commons_title':page['title'],'source_url':info.get('descriptionurl')or'https://commons.wikimedia.org/wiki/'+quote(page['title'].replace(' ','_')),'download_url':url,'original_url':info['url'],'commons_original_sha1':info['sha1'],'source_response_sha256':request_sha,'file':str(path.relative_to(FOLDER.parents[2])),'sha256':sha,'width':width,'height':height,'license':license,'license_url':clean(meta.get('LicenseUrl',{}).get('value')),'artist':clean(meta.get('Artist',{}).get('value')),'credit':clean(meta.get('Credit',{}).get('value')),'description':clean(meta.get('ImageDescription',{}).get('value')),'copyrighted':clean(meta.get('Copyrighted',{}).get('value')),'usage_terms':clean(meta.get('UsageTerms',{}).get('value')),'processing':'Wikimedia-provided web derivative when available; no local image alteration.','scientific_review':'pending','visual_review':'pending','permission_review':'pending'})
                seen.add(info['sha1'])
                if len(selected)>=args.limit:break
                time.sleep(.3)
            record.write_text(json.dumps({'group':group,'rule_common_name':common,'taxon_query':taxon,'candidates':prior+selected,'not_approved_for_publication':True},indent=2)+'\n')
            print(json.dumps({'group':group,'candidates':len(selected),'publication_approved':False}),flush=True)
            time.sleep(1)


if __name__=='__main__':main()
