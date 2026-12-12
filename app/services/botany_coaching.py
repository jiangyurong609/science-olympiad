"""Botany coaching destinations; unassessed topics are not mastery."""
LABELS = {'botany_cells_tissues': ('Cells, tissues and microscopy',
                          'botany-core-2027-cells-tissues',
                          'Cells, tissues and microscopy'),
 'botany_competition_communities': ('Competition and plant communities',
                                    'botany-core-2027-competition-communities',
                                    'Competition and plant communities'),
 'botany_flowers_fertilization': ('Flowers, pollination and fertilization',
                                  'botany-core-2027-flowers-fertilization',
                                  'Flowers, pollination and fertilization'),
 'botany_genetics_breeding': ('Plant genetics, breeding and GMOs',
                              'botany-core-2027-genetics-breeding',
                              'Plant genetics, breeding and GMOs'),
 'botany_global_cycles': ('Plants in energy and nutrient cycles',
                          'botany-core-2027-global-cycles',
                          'Plants in energy and nutrient cycles'),
 'botany_groups_life_cycles': ('Plant groups and life cycles',
                               'botany-core-2027-groups-life-cycles',
                               'Plant groups and life cycles'),
 'botany_health_diagnosis': ('Nutrient deficiency or infection?',
                             'botany-core-2027-health-diagnosis',
                             'Nutrient deficiency or infection?'),
 'botany_history_evolution': ('Botanical history and fossil evidence',
                              'botany-core-2027-history-evolution',
                              'Botanical history and fossil evidence'),
 'botany_hormones_tropisms': ('Growth signals and tropisms',
                              'botany-core-2027-hormones-tropisms',
                              'Growth signals and tropisms'),
 'botany_leaves_stomata': ('Leaves, stomata and water loss',
                           'botany-core-2027-leaves-stomata',
                           'Leaves, stomata and water loss'),
 'botany_photosynthesis_respiration': ('Photosynthesis, respiration and '
                                       'limiting factors',
                                       'botany-core-2027-photosynthesis-respiration',
                                       'Photosynthesis, respiration and '
                                       'limiting factors'),
 'botany_plant_products': ('Crops and useful plant products',
                           'botany-core-2027-plant-products',
                           'Crops and useful plant products'),
 'botany_roots_uptake': ('Roots and selective uptake',
                         'botany-core-2027-roots-uptake',
                         'Roots and selective uptake'),
 'botany_seeds_propagation': ('Seeds, fruits and propagation',
                              'botany-core-2027-seeds-propagation',
                              'Seeds, fruits and propagation'),
 'botany_stems_growth': ('Stems, meristems and wood',
                         'botany-core-2027-stems-growth',
                         'Stems, meristems and wood'),
 'botany_transport_storage': ('Transport from source to sink',
                              'botany-core-2027-transport-storage',
                              'Transport from source to sink')}

def key_for(value):
 if value in LABELS:return value
 return next((key for key,(label,*_)in LABELS.items()if value==label),None)

def topic(value):
 key=key_for(value)
 return LABELS[key][0]if key else value

def recommendation(value):
 key=key_for(value)
 if not key:return None
 label,slug,title=LABELS[key]
 return {'title':title,'url':'/courses/2027/botany-b-2027/lesson/'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state']in {'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
