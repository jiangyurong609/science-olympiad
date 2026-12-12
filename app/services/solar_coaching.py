"""Evidence-based Solar System learning destinations; missing assessment is not mastery."""
LABELS = {'solar_habitability': ('Habitability and evidence',
                        'solar-core-2027-habitability',
                        'Separate habitability from evidence of life'),
 'solar_radiation': ('Radiation and energy balance',
                     'solar-core-2027-radiation',
                     'Estimate energy balance without a calculator'),
 'solar_atmospheres': ('Atmospheric retention and pressure',
                       'solar-core-2027-atmospheres',
                       'Explain atmospheric retention and pressure'),
 'solar_orbits_tides': ('Gravity, orbits and tides',
                        'solar-core-2027-orbits-tides',
                        'Connect gravity, orbital energy and tidal heating'),
 'solar_chemistry_life': ('Water, chemistry and living systems',
                          'solar-core-2027-chemistry-life',
                          'Reason about water, reaction rates and living '
                          'systems'),
 'solar_venus': ('Venus conditions and evidence',
                 'solar-core-2027-venus',
                 'Read Venus as a test of surface and atmospheric conditions'),
 'solar_mars': ('Mars geology and atmosphere',
                'solar-core-2027-mars',
                'Use Martian geology and atmosphere to test a wetter past'),
 'solar_jovian_oceans': ('Europa and Ganymede oceans',
                         'solar-core-2027-jovian-oceans',
                         'Compare Europa and Ganymede using independent '
                         'evidence'),
 'solar_saturn_habitats': ('Enceladus and Titan habitats',
                           'solar-core-2027-saturn-habitats',
                           'Compare Enceladus plume chemistry with Titan '
                           'lakes'),
 'solar_small_bodies': ('Makemake, Bennu and 67P',
                        'solar-core-2027-small-bodies',
                        'Interpret Makemake, Bennu and 67P as chemical '
                        'records'),
 'solar_exoplanets': ('Exoplanet inference and detection',
                      'solar-core-2027-exoplanets',
                      'Infer exoplanet properties and qualify habitability'),
 'solar_inner_missions': ('Venus and Mars instruments',
                          'solar-core-2027-inner-missions',
                          'Choose Venus and Mars instruments for a science '
                          'question'),
 'solar_ocean_missions': ('Icy-moon mission tradeoffs',
                          'solar-core-2027-ocean-missions',
                          'Compare icy-moon mission measurements and '
                          'tradeoffs'),
 'solar_samples_telescopes': ('Sample return and telescope design',
                              'solar-core-2027-samples-telescopes',
                              'Match sample return and telescope design to the '
                              'evidence')}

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
 return {'title':title,'url':'/courses/2027/solar-system-b-2027/lesson/'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state']in {'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
