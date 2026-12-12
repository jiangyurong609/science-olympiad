"""Evidence-based Anatomy topic destinations; completion never implies mastery."""
def assessment_topic(test_id, position, fallback):
 """Classify the assessed skill, independently of the shared-figure family."""
 mappings={
  'ap-2027-regional-evidence-1':{
   'ap_resp_disorders':{4,10,17,19},
   'ap_digest_structure':{41,42,43,44,45},
   'ap_digest_disorders':{36},
   'ap_immune_adaptive':{71,72,73,74,75,78,80},
   'ap_immune_disorders':{69,76,77,79,90}},
  'ap-2027-regional-evidence-2':{
   'ap_resp_disorders':{3,7,20},
   'ap_digest_structure':{41,42,43,44,45,46},
   'ap_digest_disorders':{38},
   'ap_immune_adaptive':{71,72,73,74,75,76,77,78,80},
   'ap_immune_disorders':{70,79,90}}}
 return next((topic for topic,positions in mappings.get(test_id,{}).items()if position in positions),fallback)

LABELS={
 'ap_resp_structure':('Airways and exchange surfaces','resp-structure','Trace air and explain the exchange surface'),
 'ap_resp_measurement':('Ventilation and breathing records','resp-measurement','Read breathing records and calculate ventilation'),
 'ap_resp_transport':('Gas transport, exercise and altitude','resp-transport','Explain gas exchange, oxygen transport, exercise and altitude'),
 'ap_resp_disorders':('Respiratory disorder mechanisms','resp-disorders','Compare the required respiratory disorders'),
 'ap_digest_structure':('Digestive route, layers and linings','digest-structure','Trace digestion through organs, layers and linings'),
 'ap_digest_processes':('Digestion, enzymes and absorption','digest-processes','Connect motility, enzymes and nutrient absorption'),
 'ap_digest_disorders':('Digestive disruption, exercise and obesity','digest-disorders','Explain digestive disruption, exercise and obesity'),
 'ap_immune_organization':('Immune organs and innate defenses','immune-organization','Locate immune defenses and explain innate recognition'),
 'ap_immune_adaptive':('Adaptive immunity and memory','immune-adaptive','Explain antigen recognition, antibodies and memory'),
 'ap_immune_hypersensitivity':('Hypersensitivity mechanisms','immune-hypersensitivity','Distinguish four hypersensitivity mechanisms'),
 'ap_immune_disorders':('Immunodeficiency and autoimmunity','immune-disorders','Compare immunodeficiency and autoimmunity'),
 'ap_integrated_evidence':('Reasoning across the three systems','integrated-evidence','Explain unfamiliar evidence across the three systems'),
 'ap_advanced_respiratory':('State/Nationals: respiratory extensions','advanced-respiratory','State/Nationals: respiratory control, disease and treatment'),
 'ap_advanced_digestive':('State/Nationals: digestive extensions','advanced-digestive','State/Nationals: digestive extensions and treatment'),
 'ap_advanced_immune':('State/Nationals: immune extensions','advanced-immune','State/Nationals: transplantation, immunotherapy and treatment'),
}
def key_for(value):
 if value in LABELS:return value
 return next((k for k,(label,*_)in LABELS.items()if value==label),None)
def topic(value):
 key=key_for(value)
 return LABELS[key][0]if key else value
def recommendation(value):
 key=key_for(value)
 if not key:return None
 label,slug,title=LABELS[key]
 return{'title':title,'url':'/courses/2027/anatomy-and-physiology-b-2027/lesson/ap-core-2027-'+slug}
def coverage(rows):
 return[{'topic':label,'graded':sum(r['state']in{'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
