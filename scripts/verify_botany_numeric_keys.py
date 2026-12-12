"""Independently derive all sixteen numeric keys from the retained exercise inputs."""
import json
from decimal import Decimal as D
from app.services.botany_content import FOLDER,records
from scripts.review_rm_course_bridge import digest

def derive(slug,r):
 if slug=='cells-tissues':return D(str(r['cell_pixels']))*D(str(r['scale_bar_micrometres']))/D(str(r['scale_bar_pixels']))
 if slug=='leaves-stomata':return(D(str(r['start_g']))-D(str(r['end_g']))-D(str(r['control_evaporation_g'])))/D(str(r['minutes']))
 if slug=='transport-storage':return D(str(r['tracer_distance_cm']))/D(str(r['minutes']))
 if slug=='photosynthesis-respiration':return D(str(r['net_CO2_uptake']))+D(str(r['respiration_CO2_release']))
 if slug=='seeds-propagation':return D(r['germinated'])*100/D(r['tested'])
 if slug=='genetics-breeding':return D(r['total_offspring'])/2
 if slug=='global-cycles':return D(r['GPP'])-D(r['autotrophic_respiration'])
 if slug=='competition-communities':
  a=D(str(r['single_species_mass_per_plant_g']));b=D(str(r['mixed_species_mass_per_focal_plant_g']));return(a-b)*100/a
 raise ValueError(slug)

def derive_second_paper(slug, r):
 d=lambda key:D(str(r[key]))
 if slug=='cells-tissues':return d('eyepiece_factor')*d('objective_factor')
 if slug=='leaves-stomata':return (d('A_loss_g')/d('A_minutes')/d('A_area_cm2'))/(d('B_loss_g')/d('B_minutes')/d('B_area_cm2'))
 if slug=='transport-storage':return d('concentration_g_per_mL')*d('flow_mL_per_minute')*d('minutes')
 if slug=='photosynthesis-respiration':return d('light_low')-d('net_low')*(d('light_high')-d('light_low'))/(d('net_high')-d('net_low'))
 if slug=='seeds-propagation':return d('haploid_n')*(d('polar_nuclei')+d('sperm_nuclei'))
 if slug=='genetics-breeding':return d('diploid_chromosomes')/d('meiotic_reduction_factor')
 if slug=='global-cycles':return d('initial_nitrate_N')+d('nitrification_addition')-d('uptake_removal')-d('leaching_removal')-d('denitrification_removal')
 if slug=='competition-communities':return (d('focal_count')*d('focal_mean_g')+d('neighbor_count')*d('neighbor_mean_g'))/d('area_m2')
 raise ValueError(slug)

def main():
 suite=json.load(open(FOLDER/'exams.json'));rows=[]
 for t in suite['tests']:
  v=int(t['test_id'].rsplit('-',1)[1]);data=records(v)
  for i in t['items']:
   if i['question_type']!='numeric':continue
   inputs=i['numeric_inputs']if v==2 else data[i['kind']]
   calculated=derive_second_paper(i['kind'],inputs)if v==2 else derive(i['kind'],inputs)
   assert abs(calculated-D(str(i['answer'])))<=D(str(i['tolerance'])),i['position']
   rows.append({'test_id':t['test_id'],'position':i['position'],'topic':i['kind'],'inputs':inputs,'independently_derived':str(calculated),'authored_answer':i['answer'],'passed':True})
 assert len(rows)==16
 (FOLDER/'numeric-key-verification.json').write_text(json.dumps({'suite_sha256':digest(suite),'all_passed':True,'checks':rows},indent=2)+'\n');print(json.dumps({'numeric_keys_verified':len(rows)}))
if __name__=='__main__':main()
