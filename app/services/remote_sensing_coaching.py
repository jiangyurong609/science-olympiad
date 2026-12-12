"""Remote Sensing coaching destinations; unassessed topics are not mastery."""
LABELS = {'remote_atmosphere_quality': ('Separate atmospheric effects from surface change',
                               'remote-core-2027-atmosphere-quality',
                               'Separate atmospheric effects from surface change'),
 'remote_change_impacts': ('Measure land-cover change and its limits',
                           'remote-core-2027-change-impacts',
                           'Measure land-cover change and its limits'),
 'remote_flood_fire_landslides': ('Interpret flood, fire and landslide evidence',
                                  'remote-core-2027-flood-fire-landslides',
                                  'Interpret flood, fire and landslide evidence'),
 'remote_land_classification': ('Classify land cover and test the map',
                                'remote-core-2027-land-classification',
                                'Classify land cover and test the map'),
 'remote_light_interactions': ('Explain the signal before reading the image',
                               'remote-core-2027-light-interactions',
                               'Explain the signal before reading the image'),
 'remote_map_evidence': ('Read map metadata and measure distance',
                         'remote-core-2027-map-evidence',
                         'Read map metadata and measure distance'),
 'remote_observation_plan': ('Build a defensible monitoring comparison',
                             'remote-core-2027-observation-plan',
                             'Build a defensible monitoring comparison'),
 'remote_orbits_coverage': ('Match an orbit to coverage and timing',
                            'remote-core-2027-orbits-coverage',
                            'Match an orbit to coverage and timing'),
 'remote_radar_elevation': ('Interpret radar, range and surface movement',
                            'remote-core-2027-radar-elevation',
                            'Interpret radar, range and surface movement'),
 'remote_resolution_missions': ('Compare permitted missions and resolutions',
                                'remote-core-2027-resolution-missions',
                                'Compare permitted missions and resolutions'),
 'remote_sensor_choice': ('Choose a sensor for the observation',
                          'remote-core-2027-sensor-choice',
                          'Choose a sensor for the observation'),
 'remote_spectral_composites': ('Decode natural and false color',
                                'remote-core-2027-spectral-composites',
                                'Decode natural and false color'),
 'remote_terrain_contours': ('Read elevation, contours and gradients',
                             'remote-core-2027-terrain-contours',
                             'Read elevation, contours and gradients'),
 'remote_thermal_surfaces': ('Interpret surface temperature and urban heat',
                             'remote-core-2027-thermal-surfaces',
                             'Interpret surface temperature and urban heat'),
 'remote_vegetation_rivers_ice': ('Follow vegetation, glaciers and rivers',
                                  'remote-core-2027-vegetation-rivers-ice',
                                  'Follow vegetation, glaciers and rivers'),
 'remote_wave_temperature': ('Use the two permitted light equations',
                             'remote-core-2027-wave-temperature',
                             'Use the two permitted light equations')}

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
 return {'title':title,'url':'/courses/2027/remote-sensing-b-2027/lesson/'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state']in {'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
