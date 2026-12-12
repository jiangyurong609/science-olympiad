"""Circuit Lab coaching destinations; unassessed topics are not mastery."""
LABELS = {'circuit_lab_binary_gates': ('Binary numbers, gates and truth tables',
                              'circuit-lab-core-2027-binary-gates',
                              'Binary numbers, gates and truth tables'),
 'circuit_lab_boolean': ('Boolean expressions and universal gates',
                         'circuit-lab-core-2027-boolean',
                         'Boolean expressions and universal gates'),
 'circuit_lab_charge_fields': ('Charge, fields and static electricity',
                               'circuit-lab-core-2027-charge-fields',
                               'Charge, fields and static electricity'),
 'circuit_lab_combinational': ('Multiplexers and adders',
                               'circuit-lab-core-2027-combinational',
                               'Multiplexers and adders'),
 'circuit_lab_current_voltage': ('Current, voltage and Ohm’s law',
                                 'circuit-lab-core-2027-current-voltage',
                                 'Current, voltage and Ohm’s law'),
 'circuit_lab_dc_ac_safety': ('DC, AC and safe practice',
                              'circuit-lab-core-2027-dc-ac-safety',
                              'DC, AC and safe practice'),
 'circuit_lab_diodes_leds': ('PN diodes and LED circuits',
                             'circuit-lab-core-2027-diodes-leds',
                             'PN diodes and LED circuits'),
 'circuit_lab_history': ('Seven discoveries behind the circuit',
                         'circuit-lab-core-2027-history',
                         'Seven discoveries behind the circuit'),
 'circuit_lab_kirchhoff_extension': ('State and Nationals: Kirchhoff’s laws',
                                     'circuit-lab-core-2027-kirchhoff-extension',
                                     'State and Nationals: Kirchhoff’s laws'),
 'circuit_lab_meters_breadboards': ('Meters, breadboards and troubleshooting',
                                    'circuit-lab-core-2027-meters-breadboards',
                                    'Meters, breadboards and troubleshooting'),
 'circuit_lab_parallel_networks': ('Parallel and mixed DC networks',
                                   'circuit-lab-core-2027-parallel-networks',
                                   'Parallel and mixed DC networks'),
 'circuit_lab_power_energy': ('Power, energy and charger labels',
                              'circuit-lab-core-2027-power-energy',
                              'Power, energy and charger labels'),
 'circuit_lab_protection': ('Fuses, breakers and GFCIs',
                            'circuit-lab-core-2027-protection',
                            'Fuses, breakers and GFCIs'),
 'circuit_lab_resistors': ('Resistance, tolerance and measurements',
                           'circuit-lab-core-2027-resistors',
                           'Resistance, tolerance and measurements'),
 'circuit_lab_series_schematics': ('Read schematics and series circuits',
                                   'circuit-lab-core-2027-series-schematics',
                                   'Read schematics and series circuits'),
 'circuit_lab_switches_relays': ('Switches, relays and control paths',
                                 'circuit-lab-core-2027-switches-relays',
                                 'Switches, relays and control paths')}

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
 return {'title':title,'url':'/courses/2027/circuit-lab-b-2027/lesson/'+slug}

def coverage(rows):
 return [{'topic':label,'graded':sum(r['state']in {'correct','partial','incorrect','unanswered'}for r in rows if key_for(r['topic'])==key),'lesson':recommendation(key)}for key,(label,*_)in LABELS.items()]
