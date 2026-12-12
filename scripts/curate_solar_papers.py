"""Condense retained drafts into 60 substantive items, including short written recall.

No database writes or review approval. Earlier 85-item drafts and all critiques
remain available. Current official rules prescribe time/scope, not question count.
"""
import copy,json,random
from app.services.solar_content import FOLDER

CONCEPT_DROP={1:{1,3,4},2:{2,3,5}}
VISUAL_KEEP={
 1:{56,58,60,61,62,64,66,67,70,72,73,75,76,78,79,81,83,84},
 2:{56,58,60,61,63,64,66,68,70,72,74,75,76,78,79,81,83,85},
}
LOW_YIELD_DROP={
 1:{6,12,14,20,25,27,28,58,62,67,75,76},
 2:{7,9,12,15,17,21,26,56,61,63,70,75},
}

def brief(i,stem,answer,criterion,accepted=()):
 i.update(stem=stem,explanation=answer+' '+criterion,question_type='short_answer',choices=[],correct_index=None,answer=answer,key_value=answer,accepted=[answer,*accepted],rubric_criteria=[criterion],rubric='One point for the requested answer. Accept scientifically equivalent wording. '+criterion,points=1,tolerance=None,estimated_seconds=35)
 i['grading_context']={**i['grading_context'],'criteria':[criterion]}


def add_source(i,url):
 i['science_source']=url;i['science_sources']=list(dict.fromkeys([*i['science_sources'],url]));i['grading_context']['reference_sources']=i['science_sources']


def extra(base,key,stem,choices,explanation,sources,coverage):
 i=copy.deepcopy(base);i.update(curated_new_id=key,draft_position_before_condensing=None,stem=stem,choices=choices,correct_index=0,answer=choices[0],key_value=choices[0],explanation=explanation,question_type='single_choice',points=1,accepted=[],rubric_criteria=[],rubric='One point for the correct selection.',assets=[],figures=[],tolerance=None,topic='solar_small_bodies',teaching_topic='solar_small_bodies',science_source=sources[0],science_sources=sources,coverage=coverage,data_interpretation=True,tier='medium',estimated_seconds=25,grading_context={'figure_data':{},'criteria':[],'reference_sources':sources})
 i['spec']={**i['spec'],'coverage':coverage,'curated_new_id':key};return i


def curate(items,variant,test_id):
 retained=[];removed=[]
 for i in items:
  old=i['position'];i['draft_position_before_condensing']=old
  if old in CONCEPT_DROP[variant] or(old>=56 and old not in VISUAL_KEEP[variant]):removed.append(old);continue
  i['points']=3 if i['question_type']=='short_answer'else 1
  i['estimated_seconds']=65 if i['question_type']=='short_answer'else 25
  if i['question_type']!='short_answer':i['rubric_criteria']=[]
  retained.append(i)
 by_old={i['draft_position_before_condensing']:i for i in retained}
 # Explicit brief responses replace giveaway choices. None promises method
 # credit; the14 substantive explanations retain three independent points.
 i=by_old[6]
 brief(i,'A molecule is an amino-acid polymer folded into a shape that catalyzes a reaction. Name its macromolecule class. Give one word.','Protein','Identifies a protein, not merely an enzyme function or another macromolecule class.',('Proteins',))
 i=by_old[7]
 brief(i,'A water-ice sample lacks long-range crystal order. Name this structural form of ice. Give a short phrase.','Amorphous ice','Identifies amorphous/noncrystalline water ice; does not confuse it with crystalline ice or a clathrate.',('Amorphous','Noncrystalline ice'))
 i=by_old[9]
 if variant==1:
  brief(i,'An idealized clathrate unit has46water molecules and8guest molecules. What fraction of all molecules are guests? Give an exact fraction.','4/27','Gives the exact fraction8/(46+8)=4/27 or an equivalent exact fraction. A guest/water ratio alone is a different quantity.',('8/54',))
 else:
  brief(i,'A hypothetical clathrate has10available gas-hosting sites, of which8are occupied. What fraction of sites are occupied? Give an exact fraction.','4/5','Gives8/10=4/5 or an equivalent exact fraction for occupied/available sites.',('8/10',))
 i=by_old[22]
 brief(i,'Which permitted Venus mission uses an atmospheric descent probe to measure a local vertical profile of pressure, temperature and composition? Name the mission.','DAVINCI','Names DAVINCI or its atmospheric probe, rather than an orbital mapping mission.',('DAVINCI probe',))
 add_source(i,'https://science.nasa.gov/mission/davinci/')
 i=by_old[26]
 brief(i,'JUICE needs to investigate layering below an icy surface. Name the instrument class that sends radio waves and measures subsurface echoes. Give the class or the JUICE instrument name.','Ice-penetrating radar','Identifies ice-penetrating/sounding radar or RIME; surface imaging or magnetometry alone is not the requested echo technique.',('RIME','Radar sounding'))
 add_source(i,'https://www.esa.int/media/juice-s-instruments')
 if variant==1:
  i=by_old[27]
  brief(i,'In a Galileo-inspired design case, the high-gain antenna fails but low-gain communication remains. Give one technically valid adaptation that can recover science return.','Use the low-gain link at a lower data rate.','Gives a valid communications adaptation, such as low-gain transmission, stronger ground reception/arraying, improved compression or software/data-priority changes. Does not require every example.')
  add_source(i,'https://science.nasa.gov/mission/galileo/')
  brief(by_old[56],'In the attached Venus radar reconstruction, name one physical surface property that could contribute to bright–dark radar-return contrasts. Give a short phrase.','Surface roughness','Identifies a relevant property such as roughness, dielectric/compositional properties or local facet orientation/slope. Brightness alone is not a direct temperature measurement.',('Roughness','Dielectric properties','Surface orientation'))
  brief(by_old[58],'A bright–dark boundary is visible in the attached Venus radar reconstruction. What additional measured quantity would test whether it corresponds to a height change rather than only a scattering change? Give a short phrase.','Surface elevation or topography','Requests independent elevation/topographic information, for example altimetry or interferometric topography, to distinguish height from radar brightness.',('Topography','Elevation','Radar altimetry','Interferometric topography'))
  brief(by_old[67],'The attached Ganymede image shows contrasting terrains. What instrument class most directly tests whether the exposed materials have different ice or mineral compositions? Give a class, not an essay.','Imaging spectroscopy','Identifies wavelength-resolved spectroscopy/imaging spectrometry or MAJIS as the direct composition-related measurement; morphology alone is insufficient.',('Imaging spectrometer','MAJIS','Spectroscopy'))
  brief(by_old[75],'For the plume visible in the attached Enceladus image, name one direct method of determining the composition of incoming ice grains. Give a short phrase.','Collect and chemically analyze plume grains with a particle or mass analyzer.','Describes direct grain sampling/compositional analysis, such as impact-ionization mass spectrometry or a suitable dust analyzer. An image alone is not a chemical analysis.',('Mass spectrometry of plume grains','Particle composition analysis','Cosmic Dust Analyzer'))
  brief(by_old[76],'Compare both observed minima with the supplied reference markers in the attached synthetic spectrum. Give the better-matching template name.','Template W','Matches both bands to Template W; a single matching wavelength is not enough.',('W',))
  brief(by_old[81],'Use the attached synthetic transit period. A second planet orbits the same star with period24days. Both planets have negligible mass compared with the star. Under Keplerian motion, give its semimajor axis divided by that of the plotted planet as an exact expression.','Cube root of16','Gives cube root of 16, 4^(2/3), or an equivalent exact expression. No working is required.',('∛16','16^(1/3)','4^(2/3)'))
  add_source(by_old[81],'https://openstax.org/books/astronomy-2e/pages/3-1-the-laws-of-planetary-motion')
  # Environmental interpretation, abiotic alternatives and follow-up are a direct
  # assessment of the introductory habitability/evidence lesson.
  by_old[52]['topic']=by_old[52]['teaching_topic']='solar_habitability'
 else:
  brief(by_old[28],'Why did a controlled Cassini end-of-mission disposal help protect Enceladus and Titan? Name the planetary-protection concern in a short phrase.','Avoid forward contamination of potentially habitable moons.','Identifies avoiding spacecraft/terrestrial biological contamination of potentially habitable targets; does not assume those targets are inhabited.',('Preventing microbial contamination','Forward contamination'))
  add_source(by_old[28],'https://science.nasa.gov/mission/cassini/')
  brief(by_old[56],'The Venus radar reconstruction shows a bright region. What independent physical quantity is needed before claiming that it is higher terrain? Give a short phrase.','Elevation or topographic height','Requests a height/elevation measurement, such as altimetry or interferometric topography; a brighter radar return alone does not establish greater elevation.',('Topography','Elevation','Radar altimetry'))
  brief(by_old[60],'The Venus radar image maps regional patterns. What complementary measurement class can constrain surface material through wavelength-dependent emission or reflection in suitable atmospheric windows? Give a short phrase.','Spectroscopy or spectral emissivity mapping','Identifies wavelength-resolved spectroscopy/emissivity mapping suited to the surface; a camera brightness or pressure profile alone does not provide this compositional signal.',('Spectroscopy','Emissivity spectroscopy','Spectral emissivity mapping'))
  brief(by_old[68],'The Ganymede figure combines a detailed inset with wider context. Before comparing crater densities between terrains, what sampling or image-scale condition should be controlled? Give one concise condition.','Compare equivalent areas at matched effective spatial resolution.','Controls area normalization and/or matched completeness/spatial resolution so a difference in detectability is not mistaken for a crater-density difference. Accept another justified equivalent control.')
  brief(by_old[74],'The attached Titan mosaic contains a radar-dark region. Give one additional observation that would help distinguish a liquid surface from another low-return terrain. Name the observation, not a life claim.','Repeat calibrated radar views at different geometries and examine shoreline/channel morphology.','Proposes a justified discriminating observation, such as calibrated repeat radar geometries plus morphology, a suitably interpreted specular reflection or independent composition-sensitive evidence. Mere contrast stretching is not independent evidence.')
  brief(by_old[76],'Use both observed minima and the supplied markers in the attached synthetic spectrum. Give the better-matching template name.','Template M','Matches both bands to Template M rather than inferring material from one feature.',('M',))
  brief(by_old[81],'Planet A has the period in the attached synthetic transit plot. Planet B has a4-day period and the same semimajor axis around a different star. Both planets have negligible mass compared with their host stars. Use T² proportional to a³/M_star. Give host-mass ratio M_B/M_A as an exact number.','4','Gives the host-mass ratio 4 or an equivalent exact answer. No working is required.',('4.0','4:1'))
  add_source(by_old[81],'https://openstax.org/books/university-physics-volume-1/pages/13-4-satellite-orbits-and-energy')
 from scripts.refine_solar_paper_experience import refine
 refine(by_old,variant)
 for pos in [31,32]:
  add_source(by_old[pos],'https://openstax.org/books/astronomy-2e/pages/17-1-the-brightness-of-stars')
 if variant==1:
  add_source(by_old[55],'https://openstax.org/books/astronomy-2e/pages/17-1-the-brightness-of-stars')
  add_source(by_old[26],'https://science.nasa.gov/mission/europa-clipper/spacecraft-instruments-reason/')
  add_source(by_old[54],'https://science.nasa.gov/mission/europa-clipper/spacecraft-instruments-reason/')
 else:
  add_source(by_old[78],'https://jwst-docs.stsci.edu/known-issues/nirspec-known-issues')
 retained=[i for i in retained if i['draft_position_before_condensing']not in LOW_YIELD_DROP[variant]]
 removed.extend(sorted(LOW_YIELD_DROP[variant]))
 # Two additional object-specific tasks replace the dropped repeated concepts.
 comet=by_old[20];eso='https://www.eso.org/public/news/eso1246/';comet_source='https://science.nasa.gov/solar-system/comets/nasa-led-team-links-comet-water-to-earths-oceans/'
 if variant==1:
  a=extra(comet,'makemake-transfer','In a synthetic Makemake occultation, a pointlike star is hidden for70seconds while the shadow moves at20km/s. Assume a circular silhouette and neglect atmospheric refraction. Without knowing whether the track crosses the center, what bound follows for the radius?', ['At least700km','At most700km','Exactly1400km','At least1400km'],'The chord length is20×70=1400km. A chord cannot exceed the diameter, so the radius is at least700km. Equality requires a central chord; noncentral tracks require a larger radius.',[eso],['Makemake','Occultation geometry','Size constraints versus assumptions'])
  b=extra(comet,'comet-transfer','A synthetic two-source water model uses invented normalized isotope ratios, not actual67P measurements: comet source C has R_C=3, source A has R_A=1/2, and the mixture has R=1. Assume R=xR_C+(1−x)R_A, where x is the fraction of ordinary hydrogen atoms from C. What is x?', ['1/5','1/3','2/3','4/5'],'3x+(1−x)/2=1 gives(5/2)x=1/2, so x=1/5. This is a conditional two-source budget, not proof of the actual fraction of Earth’s water delivered by comets.',[comet_source],['67P-inspired cometary-water inference','Isotopic mixing','Conditional delivery model'])
 else:
  a=extra(comet,'makemake-transfer','Two hypotheses for Makemake are H1: a persistent global atmosphere, and H2: intermittent gas localized near volatile-rich areas. Which observing design best distinguishes their spatial and temporal predictions?', ['Repeat multichord stellar occultations at different epochs, with known sensitivity.','Repeat one broadband brightness measurement and assume unchanged geometry.','Average all surface spectra into one long-term global spectrum.','Use one nondetection to assign the same pressure to every location and epoch.'],'Multiple occultation chords sample different parts of the limb; repeat epochs test persistence. Sensitivity must be known. One averaged spectrum or one nondetection cannot separate global persistence from local/intermittent gas.',[eso,'https://science.nasa.gov/dwarf-planets/makemake/'],['Makemake','Local versus global atmosphere hypotheses','Observing design and detection limits'])
  b=extra(comet,'comet-transfer','A Rosetta-inspired67P model assumes constant active area and gas production directly proportional to incident solar flux. Synthetic observations at distances2a and a give gas-production ratios1 and16. With incident flux proportional to1/d², what follows?', ['The model predicts a factor4, so at least one assumption or measurement interpretation needs revision.','The model predicts a factor16, so both assumptions are independently confirmed.','The gas change uniquely proves the active area grew by a factor4.','Inverse-square illumination predicts a factor2, so the observations exclude sublimation.'],'Halving distance raises incident flux by4, not16. The extra production could reflect nonlinear sublimation, changed active area or another model/data issue; the two ratios do not identify one unique cause.', ['https://science.nasa.gov/solar-system/comets/67p-churyumov-gerasimenko/','https://openstax.org/books/astronomy-2e/pages/17-1-the-brightness-of-stars'],['67P','Illumination and outgassing','Testing a proportional model'])
 # Keep the new tasks within the concept block, before the twenty math tasks.
 at=next(n for n,i in enumerate(retained)if i['kind'].startswith('math-'));retained[at:at]=[a,b]
 for pos,i in enumerate(retained,1):
  i['position']=pos;i['tiebreaker']=i['draft_position_before_condensing']in[55,49]or pos==60
  if i['question_type']=='single_choice':
   answer=i['answer'];random.Random(test_id+'curated'+str(pos)).shuffle(i['choices']);i['correct_index']=i['choices'].index(answer)
  i['key_value']=i['answer'];i['spec']={**i['spec'],'coverage':i['coverage'],'draft_position_before_condensing':i['draft_position_before_condensing']}
  i['grading_context']={**i['grading_context'],'criteria':i['rubric_criteria'],'reference_sources':i['science_sources']}
 assert len(retained)==60 and sum(i['points']for i in retained)==(78 if variant==1 else 80)
 assert sum(i['question_type']=='short_answer'and i['points']==3 for i in retained)==(8 if variant==1 else 10)
 assert sum(i['question_type']=='short_answer'and i['points']==1 for i in retained)==(10 if variant==1 else 12)
 assert sum(i['question_type']=='numeric'for i in retained)==11
 # Apply the same typography to choices, answers and criteria so a presentation
 # cleanup cannot detach a key from its selected choice.
 replacements={'has46water':'has 46 water','and8guest':'and 8 guest','has10available':'has 10 available','which8are':'which 8 are','fraction8/':'fraction 8/','Gives8/':'Gives 8/','period24days':'period 24 days','of16':'of 16','Reads6days':'Reads 6 days','obtains(24':'obtains (24','a4-day':'a 4-day','Reads8days':'Reads 8 days','for70seconds':'for 70 seconds','at20km/s':'at 20 km/s','least700km':'least 700 km','most700km':'most 700 km','Exactly1400km':'Exactly 1400 km','least1400km':'least 1400 km','is20×70=1400km':'is 20×70=1400 km','actual67P':'actual 67P','gives(5/2)':'gives (5/2)','Rosetta-inspired67P':'Rosetta-inspired 67P','distances2a':'distances 2a','ratios1 and16':'ratios 1 and 16','to1/d²':'to 1/d²','factor4':'factor 4','factor16':'factor 16','factor2':'factor 2','by4, not16':'by 4, not 16'}
 def tidy(value):
  if not isinstance(value,str):return value
  for before,after in replacements.items():value=value.replace(before,after)
  return value
 for i in retained:
  for field in ['stem','answer','explanation','rubric']:i[field]=tidy(i[field])
  i['choices']=[tidy(c)for c in i['choices']]
  i['rubric_criteria']=[tidy(c)for c in i['rubric_criteria']]
  i['grading_context']['criteria']=i['rubric_criteria']
  i['key_value']=i['answer']
  i['accepted']=list(dict.fromkeys([i['answer'],*[tidy(c)for c in i.get('accepted',[])]]))if i['question_type']=='short_answer'else[]
 return retained,{'removed_draft_positions':removed,'new_tasks':['makemake-transfer','comet-transfer'],'reason':'Remove repetitive follow-ups and replace giveaway choices with brief written responses. Preserve 20 math tasks and 10 three-component explanations; add distinct Makemake/67P evidence tasks. Official2027rules set50minutes and no calculator, not a fixed item count.','human_expert_approval':False,'student_timing_calibration':False}
