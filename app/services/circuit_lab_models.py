"""Declared original exam inputs; derived keys checked separately before release."""
def records(v):
 assert v in [1,2]
 if v==1:
  return {
   'charge-fields':{'numeric_answer':9,'task':'Point charges+2.0 nC and−5.0 nC at0.10 m in air, k=9.0e9 N m²/C². Find force magnitude in micronewtons; sign interpreted separately.'},
   'current-voltage':{'numeric_answer':6,'task':'0.018 C passes a point in3.0 s. Find average conventional current in mA.'},
   'resistors':{'numeric_answer':10.5,'task':'Supplied lookup: brown=1, black=0, orange multiplier=1000, gold tolerance=±5%. A four-band brown-black-orange-gold resistor: calculate upper nominal-tolerance resistance bound in kΩ.'},
   'series-schematics':{'numeric_answer':450,'task':'Use actual figure:9 V source,150 Ω and300 Ω series. Find equivalent resistance in Ω.'},
   'parallel-networks':{'numeric_answer':27.27,'task':'Use actual mixed figure:9 V,150 Ω in series with300 Ω parallel450 Ω. Find source current in mA rounded to0.01 mA. All resistors fixed ohmic, ideal source/wires.'},
   'power-energy':{'numeric_answer':1.44,'task':'Nominal3.6 V1.5 Ah battery charges from5.0 V1.0 A constant maximum charger output at75% constant energy efficiency. Assume nominal battery voltage and no taper. Find modeled charging time in h, nearest0.01 h.'},
   'diodes-leds':{'numeric_answer':400,'task':'Ideal6.0 V DC source, one forward LED with specified fixed2.0 V drop at desired10 mA. Series resistance needed in Ω. Positive source→anode→LED cathode→resistor→source negative.'},
   'combinational':{'numeric_answer':19,'task':'Add whole-number binary1101₂+0110₂. Enter the decimal value of their sum.'},
   'meters-breadboards':{'numeric_answer':2,'task':'Ideal12 V source,4.00 kΩ known resistor in series with unknown R_X; ideal high-resistance voltmeter across R_X reads4.00 V. Find R_X in kΩ. Define source positive→known→unknown→negative.'},
  }
 return {
  'charge-fields':{'numeric_answer':4,'task':'Initial point-charge force magnitude18 μN. Double one charge, triple separation, other charge and medium unchanged. Find new magnitude in μN.'},
  'current-voltage':{'numeric_answer':5,'task':'An ideal12 V DC supply transfers2.4 J of electrical energy in40 s through a fixed ohmic load. Find average current in mA.'},
  'resistors':{'numeric_answer':0.18,'task':'Same material/temperature uniform wire originally0.12 Ω; replacement has triple length and double cross-sectional area. Find new resistance in Ω.'},
  'series-schematics':{'numeric_answer':25,'task':'Use actual figure:15 V source,200 Ω and400 Ω in series. Find current in mA.'},
  'parallel-networks':{'numeric_answer':26.67,'task':'Use actual15 V mixed circuit:200 Ω in series with400 Ω parallel600 Ω. The600 Ω branch becomes open; other connections/resistances and source voltage unchanged. Find percent decrease in source current relative to intact circuit, nearest0.01%.'},
  'power-energy':{'numeric_answer':88.89,'task':'A negotiated charger output mode is9.0 V2.0 A. It supplies that constant output for0.75 h; measured battery energy gain is12.0 Wh. Compute charging energy efficiency as percent, nearest0.01% (battery gain/output energy). Other advertised modes are not simultaneously active.'},
  'diodes-leds':{'numeric_answer':40,'task':'An ideal9.0 V source feeds two parallel identical branches. Each branch has one forward LED with stipulated3.0 V constant drop and its own300 Ω series resistor. Calculate total source current in mA. Wires ideal; do not infer actual luminous intensity.'},
  'combinational':{'numeric_answer':4,'task':'For an ideal full adder with three independent input bits A,B,Cin, count how many of the8 input combinations give carry-out1. Enter the integer count.'},
  'meters-breadboards':{'numeric_answer':4,'task':'An ideal12 V source feeds a known100 kΩ resistor then an unknown100 kΩ resistor in series. A real voltmeter modeled as100 kΩ is connected across the unknown, so it loads it in parallel. Calculate the displayed voltage in V. Other connections ideal.'},
 }
