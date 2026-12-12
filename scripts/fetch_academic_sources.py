"""Cache public scientific references for verification. No access-control bypass or publication."""
import json,hashlib,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import httpx
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'data/review/academic-expansion-2027';OUT=BASE/'scientific-sources'
AP=[
'https://openstax.org/books/anatomy-and-physiology-2e/pages/22-1-organs-and-structures-of-the-respiratory-system',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/22-2-the-lungs',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/22-3-the-process-of-breathing',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/22-4-gas-exchange',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/22-5-transport-of-gases',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/22-6-modifications-in-respiratory-functions',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-1-overview-of-the-digestive-system',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-2-digestive-system-processes-and-regulation',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-3-the-mouth-pharynx-and-esophagus',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-4-the-stomach',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-5-the-small-and-large-intestines',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-6-accessory-organs-in-digestion-the-liver-pancreas-and-gallbladder',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/23-7-chemical-digestion-and-absorption-a-closer-look',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/21-1-anatomy-of-the-lymphatic-and-immune-systems',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/21-2-barrier-defenses-and-the-innate-immune-response',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/21-3-the-adaptive-immune-response-t-lymphocytes-and-their-functional-types',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/21-4-the-adaptive-immune-response-b-lymphocytes-and-antibodies',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/21-5-the-immune-response-against-pathogens',
'https://openstax.org/books/anatomy-and-physiology-2e/pages/21-6-diseases-associated-with-depressed-or-overactive-immune-responses',
'https://www.nhlbi.nih.gov/health/lungs','https://www.nhlbi.nih.gov/health/asthma','https://www.nhlbi.nih.gov/health/copd','https://www.nhlbi.nih.gov/health/cystic-fibrosis','https://www.nhlbi.nih.gov/health/pneumonia','https://www.nhlbi.nih.gov/health/sleep-apnea',
'https://www.niddk.nih.gov/health-information/digestive-diseases/digestive-system-how-it-works',
'https://www.niddk.nih.gov/health-information/digestive-diseases/peptic-ulcers-stomach-ulcers','https://www.niddk.nih.gov/health-information/digestive-diseases/lactose-intolerance','https://www.niddk.nih.gov/health-information/digestive-diseases/hepatitis-b','https://www.niddk.nih.gov/health-information/digestive-diseases/hepatitis-c','https://www.niddk.nih.gov/health-information/digestive-diseases/diverticulosis-diverticulitis','https://www.niddk.nih.gov/health-information/digestive-diseases/crohns-disease','https://www.niddk.nih.gov/health-information/digestive-diseases/ulcerative-colitis',
'https://www.cancer.gov/types/lung','https://www.cancer.gov/types/colorectal','https://www.niaid.nih.gov/diseases-conditions/severe-combined-immunodeficiency-scid','https://www.niaid.nih.gov/diseases-conditions/common-variable-immunodeficiency-cvid',
]
AP += ['https://www.nhlbi.nih.gov/health/'+d+'/'+part for d in ['asthma','copd','cystic-fibrosis','pneumonia','sleep-apnea','idiopathic-pulmonary-fibrosis']for part in ['symptoms','causes','treatment']]
AP += ['https://www.niddk.nih.gov/health-information/digestive-diseases/'+d+'/'+part for d in ['peptic-ulcers-stomach-ulcers','lactose-intolerance','diarrhea','appendicitis','celiac-disease','crohns-disease','ulcerative-colitis','diverticulosis-diverticulitis','acid-reflux-ger-gerd-adults']for part in ['symptoms-causes','treatment']]
AP += ['https://www.niddk.nih.gov/health-information/liver-disease/viral-hepatitis/hepatitis-b','https://www.niddk.nih.gov/health-information/liver-disease/viral-hepatitis/hepatitis-c','https://www.niddk.nih.gov/health-information/endocrine-diseases/hashimotos-disease','https://www.niddk.nih.gov/health-information/endocrine-diseases/graves-disease','https://www.niams.nih.gov/health-topics/rheumatoid-arthritis','https://www.niams.nih.gov/health-topics/lupus','https://www.niams.nih.gov/health-topics/scleroderma','https://www.niams.nih.gov/health-topics/psoriasis','https://www.ninds.nih.gov/health-information/disorders/dermatomyositis','https://medlineplus.gov/multiplesclerosis.html','https://medlineplus.gov/myastheniagravis.html','https://medlineplus.gov/genetics/condition/common-variable-immune-deficiency/','https://medlineplus.gov/genetics/condition/x-linked-severe-combined-immunodeficiency/','https://www.gosh.nhs.uk/conditions-and-treatments/conditions-we-treat/severe-combined-immunodeficiency-scid/']

AP += [
'https://www.niddk.nih.gov/health-information/weight-management/adult-overweight-obesity/health-risks',
'https://www.nhlbi.nih.gov/health/pleural-disorders',
'https://www.nhlbi.nih.gov/health/pleural-disorders/treatment',
'https://www.cdc.gov/niosh/pneumoconioses/about/index.html',
'https://www.cdc.gov/niosh/mining/topics/silicosis.html',
'https://www.cdc.gov/tb/treatment/index.html',
'https://www.nhs.uk/conditions/myasthenia-gravis/treatment/',
'https://www.nhs.uk/conditions/multiple-sclerosis/treatment/',
'https://www.nhs.uk/conditions/myositis/',
'https://www.nhs.uk/conditions/anaphylaxis/',
'https://www.nhs.uk/conditions/hives/',
'https://www.nhs.uk/conditions/contact-dermatitis/treatment/',
'https://www.nhs.uk/conditions/hiv-and-aids/treatment/',
'https://www.niddk.nih.gov/health-information/liver-disease/viral-hepatitis/hepatitis-a',
'https://www.cancer.gov/types/stomach',
'https://www.cancer.gov/types/esophageal',
'https://www.cancer.gov/types/pancreatic',
'https://www.cancer.gov/types/liver',
'https://www.ninds.nih.gov/sites/default/files/2025-05/inflammatory-myopathies.pdf'
]

AP += [
'https://www.nhlbi.nih.gov/health/ards',
'https://www.nhlbi.nih.gov/health/ards/treatment',
'https://www.nhlbi.nih.gov/health/heart-failure/treatment',
'https://www.nhsbt.nhs.uk/organ-transplantation/kidney/living-with-a-kidney-transplant/kidney-transplant-medicines/',
'https://www.nhs.uk/conditions/psoriatic-arthritis/',
'https://medlineplus.gov/ency/article/000820.htm',
'https://www.rch.org.au/clinicalguide/guideline_index/Serum_Sickness_and_Serum_Sickness_like_reactions_%28SSLRs%29/',
'https://www.immunology.org/policy-and-public-affairs/briefings-and-position-statements/transplant-immunology',
'https://pmc.ncbi.nlm.nih.gov/articles/PMC4869529/',
'https://www.nhs.uk/conditions/rheumatoid-arthritis/treatment/',
'https://www.nhs.uk/conditions/lupus/',
'https://www.nhs.uk/conditions/scleroderma/',
'https://www.nhs.uk/conditions/psoriasis/treatment/'
]

AP += ['https://primaryimmune.org/understanding-primary-immunodeficiency/types-of-pi/common-variable-immune-deficiency-cvid']

AP += ['https://www.niddk.nih.gov/health-information/digestive-diseases/constipation/treatment','https://www.cdc.gov/pinkbook/hcp/table-of-contents/chapter-7-diphtheria.html']

AP += ['https://meshb.nlm.nih.gov/record/ui?ui=D007105','https://meshb.nlm.nih.gov/record/ui?ui=D012713','https://ftp.cdc.gov/pub/Documents/OEL/06.%20Dotson/References/Janeway_1997.pdf']

AP += ['https://meshb.nlm.nih.gov/record/ui?ui=D001183','https://www.cancer.gov/about-cancer/causes-prevention/risk/infectious-agents/h-pylori-fact-sheet','https://www.nhs.uk/conditions/nsaids/']

AP += ['https://pubmed.ncbi.nlm.nih.gov/3468819/','https://pubmed.ncbi.nlm.nih.gov/14749685/','https://pubmed.ncbi.nlm.nih.gov/3140370/']

AP += ['https://www.accessdata.fda.gov/drugsatfda_docs/label/2021/020607s039lbl.pdf']
AP += ['https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:'+pmid+'%20AND%20SRC:MED&format=json&resultType=core'for pmid in['3140370','3468819','14749685']]

HEREDITY = ['https://www.genome.gov/genetics-glossary/'+term for term in [
 'Mendelian-Inheritance','Punnett-Square','Pedigree','Mitosis','Meiosis','Karyotype',
 'DNA','DNA-Replication','Chromatin','Chromosome','Plasmid','Mutation',
 'Transcription','Translation','Messenger-RNA','Transfer-RNA','RNA-Splicing',
 'Genetic-Drift','Founder-Effect','Population-Genetics','Gene-Regulation',
 'Incomplete-Dominance','Codominance','Genetic-Linkage','Polygenic-Trait']]
HEREDITY += [
 'https://medlineplus.gov/genetics/understanding/inheritance/inheritancepatterns/',
 'https://medlineplus.gov/genetics/understanding/howgeneswork/cellsdivide/',
 'https://medlineplus.gov/genetics/understanding/howgeneswork/makingprotein/',
 'https://medlineplus.gov/genetics/understanding/mutationsanddisorders/possiblemutations/',
 'https://www.genome.gov/about-genomics/fact-sheets/Polymerase-Chain-Reaction-Fact-Sheet',
 'https://www.genome.gov/about-genomics/fact-sheets/DNA-Sequencing-Fact-Sheet',
 'https://www.nigms.nih.gov/biobeat/2021/09/make-like-a-cell-and-split-comparing-mitosis-and-meiosis',
 'https://vanat.ahc.umn.edu/mMeiosis/',
 'https://reznikofflab.biochem.wisc.edu/wp-content/uploads/sites/1999/2023/03/14Reznikoff_Mitchell_JMB1975.pdf',
 'https://ocw.mit.edu/courses/7-01sc-fundamentals-of-biology-fall-2011/pages/molecular-biology/gene-regulation-and-the-lac-operon/',
 'https://web.mit.edu/7.03/documents/Lecture_notes_17-19.pdf',
 'https://ocw.mit.edu/courses/6-877j-computational-evolutionary-biology-fall-2005/06b1aedefb96546357e53d5a948a17ca_lec1_sum.pdf',
 'https://www.nobelprize.org/uploads/2018/06/sancar-lecture.pdf',
 'https://www.biointeractive.org/classroom-resources/population-genetics-explorer',
 'https://genome.sph.umich.edu/wiki/Biostatistics_666%3A_Course_Introduction_and_Hardy_Weinberg_Equilibrium',
 'https://www.its.caltech.edu/~bi8/yanofsky_Trp-tRNA-sensing_Ecoli_Bsubt.pdf',
 'https://rnajournal.cshlp.org/content/early/2007/06/29/rna.620507.full.pdf',
 'https://www.who.int/news-room/questions-and-answers/item/radiation-ultraviolet-%28uv%29',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:25370518%20AND%20SRC:MED&format=json&resultType=core',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:20237685%20AND%20SRC:MED&format=json&resultType=core',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:24200810%20AND%20SRC:MED&format=json&resultType=core',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:32843354%20AND%20SRC:MED&format=json&resultType=core',
 'https://wwwn.cdc.gov/PHIL/Details.aspx?pid=12503',
 'https://wwwn.cdc.gov/PHIL/Details.aspx?pid=15086',
 'https://wwwn.cdc.gov/PHIL/Details.aspx?pid=19555',
 'https://meshb.nlm.nih.gov/record/ui?ui=D022041',
 'https://www.qiagen.com/us/knowledge-and-support/knowledge-hub/bench-guide/pcr/reference-genes-and-controls/pcr-controls',
 'https://www.qiagen.com/mx/knowledge-and-support/knowledge-hub/bench-guide/pcr/introduction/pcr-conditions',
 'https://dctd.cancer.gov/data-tools-biospecimens/biospecimens-biobanks/resources/best-practices/2026-4th-edition-nci-best-practices-appendices.pdf',
 'https://elearning.uniroma1.it/pluginfile.php/248899/mod_resource/content/0/10%20-Translation.pdf',
]

DISEASE = [
 'https://www.cdc.gov/field-epi-manual/php/chapters/',
 'https://www.cdc.gov/field-epi-manual/php/chapters/field-investigation.html',
 'https://www.cdc.gov/field-epi-manual/php/chapters/analyze-interpret-data.html',
 'https://www.cdc.gov/field-epi-manual/php/chapters/defining-field-epi.html',
 'https://stacks.cdc.gov/view/cdc/13178/cdc_13178_DS1.pdf',
 'https://www.gradeworkinggroup.org/',
 'https://gdt.gradepro.org/app/handbook/handbook.html',
] + ['https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson'+str(n)+'/index.html'for n in [1,3,4,5,6]]
DISEASE += [
 'https://stacks.cdc.gov/view/cdc/6688/cdc_6688_DS1.pdf',
 'https://obssr.od.nih.gov/sites/obssr/files/Clinical-Trials.pdf',
 'https://www.cancer.gov/publications/dictionaries/cancer-terms/def/randomization',
 'https://www.cdc.gov/field-epi-manual/php/chapters/describing-epi-data.html',
 'https://www.cdc.gov/pulsenet/php/wgs/index.html',
 'https://www.cdc.gov/pulsenet/php/about.html',
 'https://wwwnc.cdc.gov/eid/article/7/3/01-7303_article',
 'https://stacks.cdc.gov/view/cdc/146307/cdc_146307_DS1.pdf',
 'https://www.fda.gov/regulatory-information/search-fda-guidance-documents/redbook-2000-vib-epidemiology',
 'https://www.cdc.gov/field-epi-manual/php/chapters/collecting-data.html',
 'https://www.igaciencia.org/crecexpo/koch/yjbm00143-0072.pdf',
 'https://www.homepages.ucl.ac.uk/~zchatt3/BSPS_2008_Presentation_03.pdf',
 'https://www.cdc.gov/field-epi-manual/php/chapters/interventions.html',
 'https://stacks.cdc.gov/view/cdc/142637/cdc_142637_DS1.pdf',
 'https://archive.cdc.gov/www_cdc_gov/coronavirus/2019-ncov/videos/keytimes/quarantineAnim.pdf',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8651979/fullTextXML',
 'https://iris.who.int/bitstream/handle/10665/43541/9241547073_eng.pdf',
 'https://www.ncbi.nlm.nih.gov/books/NBK621603/',
 'https://www.cdc.gov/prions/about/index.html',
 'https://www.cdc.gov/fungal/about/index.html',
 'https://www.cdc.gov/parasites/about/index.html',
 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2595276/',
 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2595276/pdf/yjbm00143-0072.pdf',
 'https://link.springer.com/article/10.1007/s10654-020-00703-7',
 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2589507/',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8206235/fullTextXML',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/PMC2595276/fullTextXML',
 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8206235/',
 'https://publications.iarc.who.int/uploads/media/publication_inline/0001/02/8e80e928b7b49f395b246056646e99c9da26504b.pdf',
 'https://online.stat.psu.edu/stat507/Lesson01',
 'https://www.cdc.gov/training-publichealth101/media/pdfs/introduction-to-surveillance.pdf',
 'https://www.cdc.gov/mmwr/preview/mmwrhtml/rr5013a1.htm',
 'https://www.cdc.gov/mmwr/preview/mmwrhtml/su6103a3.htm',
] + ['https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/lesson'+str(lesson)+'/section'+section+'.html'
     for lesson,sections in [(1,['1','2','3','4','5','6','7','8','9','10','11']),
                             (3,['1','2','3','4','5','6']),
                             (4,['1','2','3','4','5','6','7','8','9','10','11','12','13']),
                             (5,['1','2','3','4','5','6','7','8']),
                             (6,['1','2a','2b'])]
     for section in sections]

SOLAR = [
 'https://www.eso.org/public/news/eso1246/',
 'https://science.nasa.gov/solar-system/comets/nasa-led-team-links-comet-water-to-earths-oceans/',
 'https://home.nps.gov/articles/geologic-principles-cross-cutting-relationships.htm',
 'https://www.nps.gov/subjects/geology/relative-age-dating.htm',
 'https://openstax.org/books/astronomy-2e/pages/17-1-the-brightness-of-stars',
 'https://openstax.org/books/chemistry-2e/pages/13-2-equilibrium-constants',
 'https://openstax.org/books/astronomy-2e/pages/21-4-planets-beyond-the-solar-system-search-and-discovery',
 'https://science.nasa.gov/photojournal/lake-like-but-different/',
 'https://openstax.org/books/chemistry-2e/pages/9-5-the-kinetic-molecular-theory',
 'https://www.eso.org/public/news/eso1712/',
 'https://www.nasa.gov/news-release/nasa-telescope-reveals-largest-batch-of-earth-size-habitable-zone-planets-around-single-star/',
 'https://science.nasa.gov/dwarf-planets/makemake/',
 'https://science.nasa.gov/mars/facts/',
 'https://science.nasa.gov/jupiter/moons/ganymede/facts/',
 'https://science.nasa.gov/saturn/moons/titan/facts/',
 'https://science.nasa.gov/solar-system/comets/67p-churyumov-gerasimenko/',
]
SOLAR += ['https://science.nasa.gov/mission/'+slug+'/' for slug in [
 'venus-express','davinci','veritas','mars-2020-perseverance',
 'mars-reconnaissance-orbiter','maven','galileo','cassini','kepler','webb','rosetta']]
SOLAR += ['https://science.nasa.gov/blogs/webb/2024/06/05/reconnaissance-of-potentially-habitable-worlds-with-nasas-webb/']
SOLAR += [
 'https://science.nasa.gov/jupiter/moons/ganymede/',
 'https://science.nasa.gov/mission/galileo/galileo-science/',
 'https://www.esa.int/missions/about-us/directorates/science/rosetta/rosetta',
 'https://www.esa.int/nb/articles/about-us/directorates/science/rosetta/rosetta-factsheet',
 'https://science.nasa.gov/exoplanet-catalog/trappist-1-e/',
 'https://science.nasa.gov/exoplanet-catalog/kepler-452-b/',
 'https://science.nasa.gov/exoplanet-catalog/lhs-1140-b/',
 'https://openstax.org/books/astronomy-2e/pages/3-1-the-laws-of-planetary-motion',
 'https://openstax.org/books/astronomy-2e/pages/3-2-newtons-great-synthesis',
 'https://openstax.org/books/astronomy-2e/pages/3-3-newtons-universal-law-of-gravitation',
 'https://openstax.org/books/astronomy-2e/pages/5-2-the-electromagnetic-spectrum',
 'https://openstax.org/books/astronomy-2e/pages/5-3-spectroscopy-in-astronomy',
 'https://openstax.org/books/astronomy-2e/pages/5-6-the-doppler-effect',
 'https://openstax.org/books/chemistry-2e/pages/9-2-relating-pressure-volume-amount-and-temperature-the-ideal-gas-law',
 'https://openstax.org/books/chemistry-2e/pages/12-5-collision-theory',
 'https://openstax.org/books/chemistry-2e/pages/13-1-chemical-equilibria',
 'https://openstax.org/books/biology-2e/pages/3-introduction',
]
SOLAR += ['https://openstax.org/books/biology-2e/pages/'+slug for slug in [
 '3-1-synthesis-of-biological-macromolecules','3-2-carbohydrates','3-3-lipids','3-4-proteins','3-5-nucleic-acids']]
SOLAR += [
 'https://www.nasa.gov/news-release/nasas-asteroid-bennu-sample-reveals-mix-of-lifes-ingredients/',
 'https://www.nasa.gov/solar-system/nasa-cassini-data-reveals-building-block-for-life-in-enceladus-ocean/',
 'https://science.nasa.gov/earth/earth-observatory/climate-and-earths-energy-budget/',
 'https://www.usgs.gov/centers/whcmsc/science/gas-hydrates-primer',
 'https://science.nasa.gov/biological-physical/investigations/cell-science-04/',
 'https://ntrs.nasa.gov/api/citations/20205008330/downloads/POIWG_CS-04_Final_2020.10.06.pdf',
 'https://openstax.org/books/biology-2e/pages/22-3-prokaryotic-metabolism',
 'https://openstax.org/books/chemistry-2e/pages/11-4-colligative-properties',
 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:11539186%20AND%20SRC:MED&format=json&resultType=core',
]
SOLAR += ['https://openstax.org/books/university-physics-volume-1/pages/'+slug for slug in [
 '13-3-gravitational-potential-energy-and-total-energy','13-4-satellite-orbits-and-energy','13-6-tidal-forces']]
SOLAR += ['https://openstax.org/books/astronomy-2e/pages/'+slug for slug in [
 '10-3-the-massive-atmosphere-of-venus','10-4-the-geology-of-mars','10-5-water-and-life-on-mars']]

SOLAR += [
 'https://www.esa.int/media/juice-s-instruments',
 'https://science.nasa.gov/mission/roman-space-telescope/introducing-the-roman-space-telescope/',
 'https://science.nasa.gov/mission/roman-space-telescope/coronagraph-systems/',
 'https://www.nasa.gov/news-release/nasas-kepler-mission-discovers-bigger-older-cousin-to-earth/',
 'https://www.nasa.gov/trappist-1/',
]

SOLAR += ['https://science.nasa.gov/mission/europa-clipper/spacecraft-instruments-reason/',
          'https://science.nasa.gov/mission/europa-clipper/spacecraft-instruments/',
          'https://jwst-docs.stsci.edu/known-issues/nirspec-known-issues']

WATER = [
 'https://www.soinc.org/events/rules-corrections',
 'https://soinc.org/sites/default/files/uploaded_files/1-27%20WQ%20MARINE-ESTUARY_PDF.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/2-27-WQ_HANDOUT-GENERAL.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/3-WQ_HANDOUT-P1-ESTUARY.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/4-WQ_HANDOUT-P1-MARINE.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/5-WQ_HANDOUT-P2-CORAL-REEF.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/6-WQ_HANDOUT-P3-MARINE%20CHEM.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/7-WQ-HANDOUT-P4-SALINOMETER.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/8-27-WQ-SAMPLE_MARINE-ESTUARYdocx.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/9-WQ_EVENT%20SUPERVISOR_GUIDE.pdf',
 'https://soinc.org/sites/default/files/uploaded_files/13-REEF_INDICATOR_ORGANISMS.pdf',
 'https://www.fisheries.noaa.gov/species/nassau-grouper',
 'https://www.fisheries.noaa.gov/species/fluted-giant-clam',
 'https://www.floridamuseum.ufl.edu/discover-fish/species-profiles/humphead-wrasse/',
 'https://www.aims.gov.au/research-topics/marine-life/crown-thorns-starfish',
 'https://australian.museum/learn/animals/fishes/triangular-butterflyfish-chaetodon-baronessa/',
 'https://animaldiversity.org/accounts/Diadema_antillarum/',
 'https://animaldiversity.org/accounts/Demospongiae/',
 'https://oceanservice.noaa.gov/education/tutorial_estuaries/est10_monitor.html',
 'https://coast.noaa.gov/data/estuaries/pdf/water-quality-parameters-information-sheet.pdf',
 'https://www.epa.gov/sites/production/files/2015-09/documents/2009_03_13_estuaries_monitor_chap9.pdf',
 'https://cdn.ioos.noaa.gov/media/2019/08/2007_04_09_estuaries_monitoruments_manual.pdf',
 'https://www.epa.gov/caddis/dissolved-oxygen',
 'https://archive.epa.gov/water/archive/web/html/vms52.html',
 'https://pubs.usgs.gov/publication/sir20245049/full',
 'https://www.reefcheck.org/tropical-program/tropical-monitoring-instruction/',
]

def main():
 p=argparse.ArgumentParser();p.add_argument('--only');p.add_argument('--url',action='append');p.add_argument('--retry-failed',action='store_true');a=p.parse_args();OUT.mkdir(exist_ok=True,parents=True)
 subjects={}
 for path in (BASE/'subject-audits').glob('*-b-2027.json'):
  if a.only and a.only not in path.stem:continue
  audit=json.load(open(path))['audit'];subjects[path.stem]=[r['url']for r in audit['primary_sources_to_verify']]
 if 'anatomy-and-physiology-b-2027'in subjects:subjects['anatomy-and-physiology-b-2027']+=AP
 if 'heredity-b-2027'in subjects:subjects['heredity-b-2027']+=HEREDITY
 if 'disease-detectives-b-2027'in subjects:subjects['disease-detectives-b-2027']+=DISEASE
 if 'solar-system-b-2027'in subjects:subjects['solar-system-b-2027']+=SOLAR
 if 'water-quality-b-2027'in subjects:subjects['water-quality-b-2027']+=WATER
 if 'heredity-b-2027'in subjects and (ROOT/'data/review/heredity-2027/source-selection.json').exists():
  subjects['heredity-b-2027'] += [row['url']for row in json.loads((ROOT/'data/review/heredity-2027/source-selection.json').read_text())]
 if 'water-quality-b-2027'in subjects and (ROOT/'data/review/water-quality-2027/source-selection.json').exists():
  subjects['water-quality-b-2027'] += [row['url']for row in json.loads((ROOT/'data/review/water-quality-2027/source-selection.json').read_text())]
 if 'remote-sensing-b-2027'in subjects and (ROOT/'data/review/remote-sensing-2027/source-selection.json').exists():
  subjects['remote-sensing-b-2027'] += [row['url']for row in json.loads((ROOT/'data/review/remote-sensing-2027/source-selection.json').read_text())]
 records=json.load(open(OUT/'index.json'))if(OUT/'index.json').exists()else{}
 urls=sorted({u for v in subjects.values()for u in v if u.startswith('https://')})
 if a.url:
  assert set(a.url)<=set(urls),'Requested URLs must be in the retained subject source list'
  urls=[u for u in urls if u in a.url]
 def fetch(u):
  if records.get(u,{}).get('title','').startswith('Checking your browser'):return u,records[u]
  if not a.retry_failed and records.get(u,{}).get('status')in[400,401,403,404,429]:return u,records[u]
  if records.get(u,{}).get('usable')and not(u.lower().endswith('.pdf')and not records[u].get('pdf_extracted')):return u,records[u]
  h=hashlib.sha256(u.encode()).hexdigest();r=httpx.get(u,timeout=30,follow_redirects=True,headers={'User-Agent':'FieldstoneScienceOlympiad/1.0 (+https://science-olympiad.com; educational-content-audit)'})
  result={'url':u,'final_url':str(r.url),'status':r.status_code,'usable':False,'sha256':hashlib.sha256(r.content).hexdigest()}
  if r.status_code!=200:return u,result
  result['content_type']=r.headers.get('content-type','')
  if u.startswith('https://www.ebi.ac.uk/europepmc/')and u.endswith('/fullTextXML'):
   from xml.etree import ElementTree
   xml=ElementTree.fromstring(r.content);body_node=xml.find('.//body');title_node=xml.find('.//article-title')
   body='\n'.join(t.strip()for t in body_node.itertext()if t.strip())if body_node is not None else''
   substantive=' '.join(' '.join(p.itertext())for p in xml.findall('.//body//p')if p.find('.//ref-list')is None)
   result.update(title=' '.join(title_node.itertext())if title_node is not None else'',text_file=h+'.txt',characters=len(body),usable=len(substantive)>700,substantive_characters=len(substantive),source='Europe PMC public full-text API')
   (OUT/(h+'.txt')).write_text(body);return u,result
  if 'application/json'in result['content_type']and 'ebi.ac.uk/europepmc/'in u:
   entries=r.json().get('resultList',{}).get('result',[])
   if len(entries)!=1:return u,result
   entry=entries[0];body=BeautifulSoup(entry.get('abstractText',''),'html.parser').get_text(' ',strip=True)
   result.update(title=entry.get('title',''),text_file=h+'.txt',characters=len(body),usable=len(body)>300,pmid=entry.get('pmid'),doi=entry.get('doi'),source='Europe PMC public bibliographic/abstract API')
   (OUT/(h+'.txt')).write_text(body);return u,result
  if r.content.startswith(b'%PDF'):
   from pypdf import PdfReader
   from io import BytesIO
   reader=PdfReader(BytesIO(r.content));body='\n'.join(page.extract_text()or''for page in reader.pages[:120]);short_cdc_handout=u.endswith('/keytimes/quarantineAnim.pdf')and len(body)>300
   result.update(title=str((reader.metadata or{}).get('/Title')or u.rsplit('/',1)[-1]),pdf_extracted=True,page_count=len(reader.pages),pages_read=min(120,len(reader.pages)),text_file=h+'.txt',characters=len(body),usable=len(body)>700 or short_cdc_handout);(OUT/(h+'.pdf')).write_bytes(r.content);(OUT/(h+'.txt')).write_text(body);return u,result
  soup=BeautifulSoup(r.text,'html.parser');result['title']=soup.title.get_text(' ',strip=True)if soup.title else''
  if any(x in result['title'].lower()for x in ['just a moment','access denied','checking your browser']):return u,result
  main=soup.find('main')or soup.find('article')or soup.body or soup
  for el in main.select('script,style,nav,header,footer,aside,form,noscript'):el.decompose()
  body=main.get_text('\n',strip=True)
  short_official_glossary=u.startswith('https://www.genome.gov/genetics-glossary/')and len(body)>300 and result['title'].strip()and result['title'].lower()in body.lower()
  result.update(text_file=h+'.txt',characters=len(body),usable=len(body)>700 or bool(short_official_glossary))
  (OUT/(h+'.txt')).write_text(body);return u,result
 with ThreadPoolExecutor(max_workers=4)as pool:
  fs={pool.submit(fetch,u):u for u in urls}
  for f in as_completed(fs):
   u=fs[f]
   try:u,result=f.result();records[u]=result
   except Exception as exc:records[u]={'url':u,'usable':False,'error':type(exc).__name__}
   temporary=OUT/'index.json.tmp';temporary.write_text(json.dumps(records,indent=2)+'\n');temporary.replace(OUT/'index.json');print(json.dumps({k:records[u].get(k)for k in['url','status','title','characters','usable']}),flush=True)
 prior_subjects=json.load(open(OUT/'subjects.json'))if(OUT/'subjects.json').exists()else{}
 (OUT/'subjects.json').write_text(json.dumps({**prior_subjects,**subjects},indent=2)+'\n')
if __name__=='__main__':main()
