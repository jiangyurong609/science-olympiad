"""Recorded freshwater topics → concise labels and specific next teaching steps.

Never infer a student's misconception from a topic tag. Recommendations are study
options; untested topics remain untested. No historical question snapshot is edited.
"""
from app.services.dp_exam_profile import TOPIC_LABEL

LABELS={
 'hydrologic_cycle':('Water budgets and the hydrologic cycle','budget','Trace water and balance a reservoir'),
 'climatic_controls':('Climate and freshwater distribution','climate','Explain where fresh water is available'),
 'drainage_networks':('Watersheds and stream networks','networks','Read a basin and its stream network'),
 'rivers_streams':('Sediment, channels and river landforms','rivers','Connect channel form, landforms and adjustment'),
 'floods_hydrographs':('Streamflow, hydrographs and flood risk','floods','Read hydrographs and interpret flood risk'),
 'groundwater':('Groundwater and hydraulic head','head','Use head maps and Darcy’s law carefully'),
 'karst':('Karst processes and flow','karst','Trace karst water and its vulnerability'),
 'lakes':('Lake budgets and stratification','lakes','Explain lake origin, budgets and mixing'),
 'wetlands':('Wetland types and hydrology','wetlands','Classify wetlands using water, plants and soil'),
 'paleohydrology':('Sedimentary structures and past flow','record','Reconstruct past flow without overclaiming'),
 'water_quality':('Human impacts and water quality','impacts','Evaluate human impacts with mass and evidence'),
 'measurement_maps':('Maps, gauging and monitoring','maps','Read unfamiliar displays and plan a full paper'),
}

def key_for(value):
 if value in LABELS:return value
 for key,(label,*_) in LABELS.items():
  if value==label or TOPIC_LABEL[key] in str(value):return key
 return None

def topic(value):
 key=key_for(value)
 return LABELS[key][0] if key else value

def recommendation(value):
 key=key_for(value)
 if not key:return None
 label,slug,title=LABELS[key]
 return {'title':title,'url':'/courses/2027/dynamic-planet-b-2027/lesson/fw-core-2027-'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state'] in {'correct','partial','incorrect','unanswered'} for r in rows if key_for(r['topic'])==key),
          'lesson':recommendation(key)} for key,(label,*_) in LABELS.items()]
