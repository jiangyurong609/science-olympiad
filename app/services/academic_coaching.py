"""Subject-specific coaching dispatch, extended only after a subject's topic map exists."""
from app.services import freshwater_coaching as freshwater, meteorology_coaching as meteorology, anatomy_coaching as anatomy, heredity_coaching as heredity
from app.services import disease_coaching as disease
from app.services import solar_coaching as solar
from app.services import water_quality_coaching as water
from app.services import remote_sensing_coaching as remote
from app.services import botany_coaching as botany
from app.services import circuit_lab_coaching as circuit
MODULES={'dynamic-planet-b-2027':freshwater,'meteorology-b-2027':meteorology,'anatomy-and-physiology-b-2027':anatomy,'heredity-b-2027':heredity}
MODULES['disease-detectives-b-2027']=disease
MODULES['solar-system-b-2027']=solar
MODULES['water-quality-b-2027']=water
MODULES['remote-sensing-b-2027']=remote
MODULES['botany-b-2027']=botany
MODULES['circuit-lab-b-2027']=circuit
LABELS={key:value for module in MODULES.values()for key,value in module.LABELS.items()}

def topic(value):
 for module in MODULES.values():
  if module.key_for(value):return module.topic(value)
 return value

def labels_for(event_slug):
 module=MODULES.get(event_slug)
 return module.LABELS if module else {}

def recommendation(value,event_slug=None):
 modules=[MODULES[event_slug]] if event_slug in MODULES else [] if event_slug is not None else MODULES.values()
 for module in modules:
  found=module.recommendation(value)
  if found:return found
 return None

def coverage(rows,event_slug):
 module=MODULES.get(event_slug)
 return module.coverage(rows)if module else []
