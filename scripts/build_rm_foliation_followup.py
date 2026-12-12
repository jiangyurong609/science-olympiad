import copy,json
from pathlib import Path
x=json.load(open('output/rm-course-revamp-2026-11-29/before.json'));l=next(z for z in x['lessons'] if z['slug']=='photo-lab-foliated-metamorphic');blocks=copy.deepcopy(l['version']['content'])
for b in blocks:
 if b['type']=='opening':
  b['heading']='Foliated metamorphic rocks: compare fabric and composition'
  b['body']='Compare the seven pictured specimens and their diagnostic properties. In suitable shale-derived regional sequences, slate, phyllite, schist and gneiss commonly reflect increasing metamorphic grade. This is not a universal progression for every protolith. Mineral assemblage, bulk composition and field context are needed for a grade interpretation; grain coarseness alone is insufficient.'
 if b.get('heading')=='How to identify these at a station':
  for step in b['steps']:
   if step['label']=='Climb the ladder':step.update(label='Use the sequence conditionally',detail='Slate → phyllite → schist → gneiss is a common shale-derived regional sequence, not a compulsory path for all compositions. Describe the observed fabric before inferring grade.')
   if step['label']=='Name the visible minerals':step['detail']='Identify mica, garnet or talc from suitable evidence. These narrow the mineral content; the protolith and metamorphic conditions need composition, texture and field context.'
   if step['label']=='Check it against the List':step['detail']='For identification tasks use the appropriate 2027 List entry, including a required variety. A single property does not uniquely identify every specimen.'
   if step['label']=='Write the reason':step['detail']='Describe foliation, sheen, grain relationships or banding. Support a grade interpretation with composition-appropriate assemblage and context; do not infer exact grade from coarseness alone.'
 if b['type']=='checkpoint':
  if b['id'].endswith('check-1'):
   b['question']='In the commonly taught shale-derived regional metamorphic sequence, which order runs from lower to higher grade? This is a typical sequence, not a universal path for every rock.'
   b['explanation']='For suitable shale-derived rocks, the common regional sequence is slate → phyllite → mica schist → gneiss. Bulk composition and pressure-temperature history still control the actual assemblages and fabrics.'
  if b['id'].endswith('check-3'):
   b['question']='In a common shale-derived regional metamorphic sequence, which rock typically follows slate as grade increases?'
   b['explanation']='Phyllite commonly follows slate in that sequence; fine mica produces its characteristic silky sheen. Other protoliths need not follow this sequence.'
  if b['id'].endswith('check-4'):
   b['question']='Which listed sedimentary rock is a common protolith of slate?'
   b['explanation']='Shale commonly develops slaty cleavage during low-grade metamorphism. The other choices are already metamorphic rocks.'
  if b['id'].endswith('check-5'):
   b['question']='Among the supplied choices, which visible comparison best helps distinguish typical slate from typical phyllite?'
   b['choices'][0]='Slate’s dull planar slaty surfaces versus phyllite’s silky sheen and wavier foliation'
   b['explanation']='Fine recrystallized mica commonly gives phyllite a silky sheen and wavier surface, compared with typical dull, planar slate. Neither a universal grade ladder nor an acid test is needed for this comparison.'
   b.pop('misconception_by_choice',None)

properties={
 'Slate':('foliated; very fine recrystallized fabric','Typically dull and planar, with slaty cleavage. Commonly a low-grade product of suitable shale-derived rocks. Grade still needs assemblage and context.'),
 'Phyllite':('foliated; fine mica sheen','Fine recrystallized mica commonly gives a silky sheen and wavy foliation. It commonly follows slate in suitable shale-derived regional sequences; it is not a universal numbered grade.'),
 'Mica Schist':('foliated; visible aligned mica','Schistosity is formed by conspicuous aligned mica. Muscovite and/or biotite may be present with other minerals. Mineral assemblage and bulk composition are needed to interpret grade; not every schist is lower grade than every gneiss.'),
 'Garnet Schist':('foliated; garnet-bearing schist','Garnet porphyroblasts occur in a schistose matrix. Garnet can aid an assemblage-based grade interpretation for suitable composition; its presence alone does not establish a fixed grade.'),
 'Gneiss':('foliated; compositional banding','Distinct light and dark compositional bands are characteristic. Many gneisses are high-grade, but protolith, mineral assemblage and history matter. Banding alone does not fix temperature or a universal grade number.'),
 'Amphibolite':('metamorphic; amphibole and plagioclase','Commonly dark and composed mainly of amphibole and plagioclase, with variable fabric. Read mineral and context clues rather than identifying only from dark color.'),
 'Talc Schist (Soapstone)':('metamorphic; talc-rich','Commonly soft with a soapy feel because of abundant talc; fabric may be schistose or massive. Associated minerals vary. Use supplied properties and avoid unnecessary specimen handling.')}
for b in blocks:
 if b['type']=='property_cards':
  if 'compare-' in b.get('id',''):
   b['body']='Compare observed fabric and mineral content. These are typical descriptions, not universal grade assignments. Use any supplied acid observation as written evidence; do not perform an acid test.'
   for c in b['cards']:
    if c['name'] in properties:c['cue'],c['detail']=properties[c['name']]
  for c in b.get('cards',[]):
   if c['name']=='Shale':c['detail']='A fine-grained clastic sedimentary rock with bedding/fissility and clay- or silt-sized detrital grains. Shale is a common protolith of slate under suitable low-grade metamorphism.'
   comparisons={
    'Slate vs Shale':'Slate has slaty cleavage and a fine recrystallized fabric; shale has sedimentary bedding/fissility and clay- or silt-sized detrital grains. Both may split into planar pieces. Use a supplied texture or field-context clue when surface appearance is insufficient.',
    'Slate vs Phyllite':'Typical slate is dull with planar slaty cleavage; typical phyllite has a silky mica sheen and wavier foliation. Describe these observations rather than assigning a numbered grade.',
    'Phyllite vs Mica Schist':'Phyllite commonly has a sheen from very fine mica; mica schist commonly shows individual mica flakes and stronger schistosity. Grade requires assemblage and context as well as texture.',
    'Mica Schist vs Gneiss':'Schist emphasizes aligned, commonly visible mica; gneiss emphasizes compositional light-dark banding. The names alone do not prove a universal grade order.',
    'Amphibolite vs Gabbro':'Amphibolite commonly contains amphibole and plagioclase and may have a metamorphic fabric; typical gabbro contains pyroxene and plagioclase in an igneous interlocking texture. Dark color alone cannot distinguish them; use supplied mineral and field-context evidence.'}
   if c['name'] in comparisons:c['cue']='Compare fabric, minerals and context';c['detail']=comparisons[c['name']]
 if b['type']=='checkpoint' and b['id'].endswith('check-4'):
  b['misconception_by_choice']={str(i):name+' is already a metamorphic rock, not the sedimentary protolith asked for.' for i,name in enumerate(b['choices']) if i!=b['correct_index']}
 if b['type']=='worked_example':
  b['prompt']='A photograph could fit either slate or phyllite. The supplied observation says fine recrystallized mica gives a silky sheen and wavy foliation. Which identification is better supported, and what remains uncertain?'
  b['steps']=['Both candidates are foliated metamorphic rocks, so that classification alone does not separate them.',
   'The supplied mica sheen and wavy foliation support typical phyllite over typical dull, planar slate.',
   'Name phyllite and cite that observation. Do not infer an exact metamorphic temperature or grade number from sheen or grain size alone.']
 if b['type']=='summary':b['points'].append('Use the shale-derived sequence conditionally. Rock name, grain size or fabric alone does not determine a universal grade; mineral assemblage, composition and context matter.')

for b in blocks:
 if b['type']=='image_gallery':b['body']='These are labeled teaching photographs. Compare the visible fabrics with the descriptions. For an unlabeled identification challenge, use the related Topic Drill or a mock exam.'
 if b['type']=='checkpoint':b.pop('images',None)
 if b['type']=='steps':
  for step in b['steps']:
   if step['label']=='Layers or interlocking grains?':
    step['label']='Identify the fabric, not just layers'
    step['detail']='Look for metamorphic slaty cleavage, aligned recrystallized mica, schistosity or gneissic compositional banding. Sedimentary bedding is a different structure. Interlocking grains may occur in foliated and non-foliated rocks; they do not separate those categories by themselves.'

for b in blocks:
 if b['type']=='property_cards':
  for c in b.get('cards',[]):
   if c['name']=='Garnet Schist vs Mica Schist':
    c.update(name='Garnet-bearing schist vs mica schist without conspicuous garnet',cue='Overlapping categories',detail='Garnet schist is commonly a garnet-bearing mica schist, so these names are not mutually exclusive rock types. Visible garnet porphyroblasts in a schistose matrix support the garnet-bearing variety; use the List or task wording for the required identification.')
 if b['type']=='steps':
  for step in b['steps']:
   if step['label']=='Check it against the List':step['detail']='Check the exact 2027 National List entry. Use a specified variety only when the List or task explicitly requires it; not every identification requires a variety name. A single property does not uniquely identify every specimen.'
content={'slug':l['slug'],'expected_version':l['current_version'],'title':'Specimen practice: Foliated metamorphic rocks and their evidence','summary':'Compare the listed specimens using fabric, sheen and mineral content; interpret metamorphic grade with composition and context.','blocks':blocks,'citations':l['version']['citations']+[{'title':'NPS: Metamorphic Rocks','url':'https://www.nps.gov/subjects/geology/metamorphic.htm','locator':'Foliated and non-foliated rocks'}]}
Path('data/review/rm-course-bridge-2026-11-29/foliation-followup.json').write_text(json.dumps({'lessons':[content]},indent=2)+'\n')
