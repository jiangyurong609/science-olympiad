"""Heredity learning destinations; untested extensions never count as demonstrated mastery."""
LABELS = {'heredity_crosses': ('Mendelian probability',
                      'heredity-core-2027-crosses',
                      'Solve crosses and justify probability'),
 'heredity_dihybrid': ('Dihybrid crosses',
                       'heredity-core-2027-dihybrid',
                       'Build a two-locus cross and test its assumptions'),
 'heredity_pedigree': ('Pedigree inference',
                       'heredity-core-2027-pedigree',
                       'Test inheritance models against a family'),
 'heredity_division': ('Cell division and karyotypes',
                       'heredity-core-2027-division',
                       'Track chromosomes through division and read a karyotype'),
 'heredity_replication': ('DNA replication and organization',
                          'heredity-core-2027-replication',
                          'Read DNA direction and explain fork mechanics'),
 'heredity_mutation': ('DNA changes and protein consequences',
                       'heredity-core-2027-mutation',
                       'Classify a DNA change and derive its protein consequence'),
 'heredity_transcription': ('Transcription and RNA processing',
                            'heredity-core-2027-transcription',
                            'Connect gene regulation, transcription and RNA processing'),
 'heredity_translation': ('Translation and ribosome function',
                          'heredity-core-2027-translation',
                          'Translate a directed sequence and explain ribosome function'),
 'heredity_population': ('Population genetics',
                         'heredity-core-2027-population',
                         'Count alleles and explain population change'),
 'heredity_pcr': ('PCR and experimental controls',
                  'heredity-core-2027-pcr',
                  'Design a PCR test and interpret its controls'),
 'heredity_nonmendelian': ('State/Nationals: non-Mendelian inheritance',
                           'heredity-core-2027-nonmendelian',
                           'State/Nationals: compare non-Mendelian phenotype models'),
 'heredity_linkage': ('State/Nationals: linkage and recombination',
                      'heredity-core-2027-linkage',
                      'State/Nationals: infer phase and recombination from offspring'),
 'heredity_uv_repair': ('State/Nationals: UV damage and repair',
                        'heredity-core-2027-uv-repair',
                        'State/Nationals: distinguish UV damage from excision repair'),
 'heredity_lac': ('State/Nationals: lac regulation',
                  'heredity-core-2027-lac',
                  'State/Nationals: explain the lac operon from two signals'),
 'heredity_polygenic': ('State/Nationals: additive traits',
                        'heredity-core-2027-polygenic',
                        'State/Nationals: estimate contributing genes under an additive model'),
 'heredity_sanger': ('State/Nationals: Sanger sequencing',
                     'heredity-core-2027-sanger',
                     'State/Nationals: read a chain-termination sequence'),
 'heredity_trp': ('Nationals: trp regulation',
                  'heredity-core-2027-trp',
                  'Nationals: compare trp repression and attenuation')}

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
 return {'title':title,'url':'/courses/2027/heredity-b-2027/lesson/'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state']in {'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
