"""Exact Meteorology topic tags and lesson destinations; never invent student diagnoses."""
LABELS={
 'met_observations':('Observations, station models and METAR','observations','Read observations, station models and METAR'),
 'met_radar_satellite':('Radar and satellite interpretation','radar-satellite','Read radar and satellite products together'),
 'met_profiles':('Stüve profiles and hodographs','profiles','Interpret vertical profiles and wind shear'),
 'met_environment':('Storm environments and lifting','environment','Connect storm ingredients, fronts and terrain'),
 'met_thunderstorms':('Thunderstorm structure and evolution','thunderstorms','Distinguish storm structure and life cycle'),
 'met_winds_tornadoes':('Damaging winds and tornadoes','winds-tornadoes','Distinguish wind damage, rotation and tornado ratings'),
 'met_precipitation':('Clouds and precipitation processes','precipitation','Infer precipitation from cloud and temperature structure'),
 'met_rain_impacts':('Heavy rain, flooding and impacts','rain-impacts','Relate rainfall, runoff and impacts'),
 'met_tropical':('Tropical cyclones and storm surge','tropical','Read tropical cyclone structure and hazards'),
 'met_winter':('Winter storms and lake-effect snow','winter','Interpret winter-storm evidence'),
 'met_heat_drought':('Heat waves and drought','heat-drought','Explain heat waves and drought feedbacks'),
 'met_lightning_safety':('Lightning, warnings and protective action','lightning-safety','Connect lightning and warnings to protective action'),
 'met_cases':('Historical cases and forecast uncertainty','cases','Analyze supplied case data and forecast uncertainty'),
 'met_advanced':('State/Nationals extension','advanced','State/Nationals: Skew-T, LCL, CAPE and IDF'),
}

def key_for(value):
 if value in LABELS:return value
 return next((k for k,(label,*_)in LABELS.items()if value==label),None)

def topic(value):
 key=key_for(value)
 return LABELS[key][0] if key else value

def recommendation(value):
 key=key_for(value)
 if not key:return None
 label,slug,title=LABELS[key]
 return {'title':title,'url':'/courses/2027/meteorology-b-2027/lesson/met-core-2027-'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state']in{'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
