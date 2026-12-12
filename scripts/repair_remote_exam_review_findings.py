"""Repair retained first-review defects; no approval, DB access or publication."""
import copy,hashlib,json
from app.services.remote_sensing_content import FOLDER
from scripts.build_remote_sensing_exam_sections import CLUSTERS
GLACIER='https://nsidc.org/learn/parts-cryosphere/glaciers/science-glaciers'
SAR='https://science.data.nasa.gov/disasters/data-gallery/capella-backscatter'
RESAMPLE='https://pro.arcgis.com/en/pro-app/3.3/help/data/imagery/pixel-size-of-image-and-raster-data-pro-.htm'
SENSITIVITY='https://support.esri.com/en-us/gis-dictionary/radiometric-resolution'
INVERSE='https://openstax.org/books/university-physics-volume-2/pages/16-3-energy-carried-by-electromagnetic-waves'

def main():
 for paper in [1,2]:
  for cluster_index,(category,key,*_)in enumerate(CLUSTERS):
   path=FOLDER/'exam-drafts'/f'{paper}-{category}-{key}.json';raw=path.read_bytes();record=json.loads(raw);before=copy.deepcopy(record)
   for offset,item in enumerate(record['draft']['items']):
    pos=cluster_index*5+offset+1
    def sources(*urls):item['science_sources']=list(dict.fromkeys([*item['science_sources'],*urls]))
    def mc_answer(answer):
     item['choices'][item['correct_index']]=answer;item['answer']=answer
    if paper==1:
     if pos==4:
      item['stem']=item['stem'].replace('a larger cross-polarized component','a larger cross-polarized fraction relative to its co-polarized return');sources(SAR)
     if pos==9:
      item['stem']='Treat a surface as a greybody with temperature-independent spectral emissivity. Its temperature increases while emitting area and emissivity remain unchanged. Which result follows from qualitative thermal-radiation reasoning?'
      item['choices']=[c.replace('total emitted thermal energy','emitted thermal power')for c in item['choices']];item['answer']=item['choices'][item['correct_index']]
      item['explanation']=item['explanation'].replace('thermal energy','thermal power')
     if pos==10:
      item.update(stem='Treat a surface as a blackbody at 300 K. Use Wien’s displacement law, λmax = b/T, with b = 2898 μm·K. Give two components: (1) λmax to three significant figures; (2) its band using these supplied ranges: midwave IR about 3–5 μm, thermal/longwave IR about 8–15 μm.',answer='λmax = 2898/300 = 9.66 μm; this lies in the supplied thermal/longwave infrared range.',explanation='Dividing the stated Wien constant by absolute temperature gives 9.66 μm, within 8–15 μm.',rubric_criteria=['Calculates 9.66 μm, accepting the correct 2898/300 setup in μm despite a later arithmetic error.','Identifies thermal/longwave infrared for the calculated peak.'])
     if pos==20:
      sources('https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel1.html','https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel2.html')
      item['stem']+=' Give (1) an orbit/target geometry consideration and (2) a sensor-coverage or acquisition consideration.'
      item['answer']='Check inclination, target latitude or ground-track/repeat alignment, and check the sensor swath, pointing capability or acquisition schedule. Cloud constraints apply to optical usability, not all sensors.'
     if pos==25:
      item['answer']='(1) Terra MODIS, broad daily coverage. (2) Terra MODIS, 1000 m as the coarsest listed native band scale.'
      item['rubric_criteria'][1]='Identifies Terra MODIS and 1000 m as its coarsest listed native band scale; also accept a complete 250/500/1000 m by-band listing.'
     if pos==58:sources(RESAMPLE);item['teaching_topic']='remote_resolution_missions';item['coverage']=['Spatial resolution, nominal pixel width, resampling and boundary uncertainty']
     if pos==59:item['teaching_topic']='remote_map_evidence'
     if pos==64:sources(GLACIER)
    else:
     if pos==6:item['stem']=item['stem'].replace('A passive receiver','An instrument').replace('a passive receiver','an instrument')
     if pos==8:
      item['stem']='A small emitter is idealized as an isotropic point source. Two identical receivers face it normally, with negligible atmospheric loss. Receiver B is farther from the source than receiver A. Which qualitative result follows from inverse-square spreading of the received irradiance?'
      sources(INVERSE)
     if pos==10:
      item['answer']='The greybody Wien peak moves to shorter wavelengths as temperature increases. A thermal signal is not automatically air temperature or the exact surface kinetic temperature without appropriate emissivity and atmospheric corrections.'
      item['rubric_criteria'][1]='States that the signal is not automatically air temperature, or not an exact surface kinetic temperature/LST without appropriate emissivity and atmospheric treatment; accept either scientifically correct distinction.'
     if pos==22:sources(SENSITIVITY)
     if pos==25:item['stem']='A quarterly image product reports more retained valid observations for a particular pixel in one quarter than for the same pixel in another quarter. Give (1) what this count directly indicates and (2) one observation condition or processing factor that could change it.'
     if pos==32:
      item['choices']=['200–400 m and 400–600 m tie for the greatest gradient','Only 0–200 m has the greatest gradient','Only 600–800 m has the greatest gradient','Every segment has an identical gradient'];item['correct_index']=0;item['answer']=item['choices'][0];item['explanation']='Both middle segments rise 40 m over 200 m, giving 20%; neither alone is uniquely steepest.'
     if pos==51:mc_answer('Apply the appropriate quality mask to both dates, count forest cells only within their common spatially matched valid footprint, and divide each post-mask forest count by that common valid-cell total.')
     if pos==53:item['stem']+=' For this synthetic comparison, geometry, season and band definitions are matched; the heat/smoke entry is independently supplied event-time evidence.'
     if pos==54:item['teaching_topic']='remote_spectral_composites'
     if pos==65:sources(GLACIER)
   if record!=before:
    history=FOLDER/'exam-repair';history.mkdir(exist_ok=True);(history/(path.stem+'-'+hashlib.sha256(raw).hexdigest()+'.json')).write_bytes(raw)
    record['editorial_repair']='Retained first-review defects repaired; exact independent review still required.';path.write_text(json.dumps(record,indent=2)+'\n')
if __name__=='__main__':main()
