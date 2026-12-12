"""Disease Detectives mechanisms and matching lesson destinations."""
LABELS = {'disease_foundations': ('Choose a population question and use historical '
                         'evidence',
                         'disease-core-2027-foundations',
                         'Choose a population question and use historical '
                         'evidence'),
 'disease_natural_history': ('Trace disease development and interrupt '
                             'transmission',
                             'disease-core-2027-natural-history',
                             'Trace disease development and interrupt '
                             'transmission'),
 'disease_surveillance_process': ('Turn surveillance records into a useful '
                                  'decision',
                                  'disease-core-2027-surveillance-process',
                                  'Turn surveillance records into a useful '
                                  'decision'),
 'disease_surveillance_quality': ('Choose and evaluate a surveillance system',
                                  'disease-core-2027-surveillance-quality',
                                  'Choose and evaluate a surveillance system'),
 'disease_study_design': ('Select a study that can answer the question',
                          'disease-core-2027-study-design',
                          'Select a study that can answer the question'),
 'disease_outbreak': ('Build a case definition and revise an investigation',
                      'disease-core-2027-outbreak',
                      'Build a case definition and revise an investigation'),
 'disease_curves': ('Read onset patterns and estimate an exposure window',
                    'disease-core-2027-curves',
                    'Read onset patterns and estimate an exposure window'),
 'disease_descriptive': ('Read line lists, maps and subdivided tables',
                         'disease-core-2027-descriptive',
                         'Read line lists, maps and subdivided tables'),
 'disease_cohort': ('Derive attack rates and compare cohort risks',
                    'disease-core-2027-cohort',
                    'Derive attack rates and compare cohort risks'),
 'disease_case_control': ('Calculate exposure odds without inventing '
                          'population risk',
                          'disease-core-2027-case-control',
                          'Calculate exposure odds without inventing '
                          'population risk'),
 'disease_molecular': ('Combine molecular similarity with outbreak evidence',
                       'disease-core-2027-molecular',
                       'Combine molecular similarity with outbreak evidence'),
 'disease_causality': ('Compare causal explanations and the evidence they need',
                       'disease-core-2027-causality',
                       'Compare causal explanations and the evidence they '
                       'need'),
 'disease_frequency': ('Choose the denominator and interpret population '
                       'frequency',
                       'disease-core-2027-frequency',
                       'Choose the denominator and interpret population '
                       'frequency'),
 'disease_prevention': ('Choose control measures and evaluate their effect',
                        'disease-core-2027-prevention',
                        'Choose control measures and evaluate their effect'),
 'disease_bias': ('State/Nationals: Test alternative explanations and read '
                  'stratified results',
                  'disease-core-2027-bias',
                  'Test alternative explanations and read stratified results'),
 'disease_vaccines': ('State/Nationals: Estimate vaccine protection and '
                      'qualify a herd threshold',
                      'disease-core-2027-vaccines',
                      'Estimate vaccine protection and qualify a herd '
                      'threshold')}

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
 return {'title':title,'url':'/courses/2027/disease-detectives-b-2027/lesson/'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state']in {'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
