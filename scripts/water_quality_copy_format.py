"""Whitespace-only typography for scientific prose; never edits values or keys."""
import re


def readable(text):
    before=text
    text=re.sub(r'(?<=\d)(?=(?:mg|kg|mm|cm|mL|m³|m²|NTU|hours?|days?|fish|cost)\b)', ' ', text)
    for a,b in [('mgN','mg N'),('mgP','mg P'),('mgO','mg O'),('kgN','kg N'),('seawaterg/kg','seawater g/kg'),('useC₁','use C₁'),('effectiveQis','effective Q is'),('initialΩ','initial Ω'),('newΩ','new Ω'),('fixedKsp','fixed Ksp'),('andKsp','and Ksp'),('lowerpH','lower pH')]:text=text.replace(a,b)
    text=re.sub(r'(?<=\d)(?=(?:mg|kg|mm|cm|mL|m³|m²|NTU|ppt|hours?|days?|fish|cost))',' ',text)
    text=re.sub(r'\b(Plan|Site|Station|Sample|Tank|option|filter)([ABXY])\b',r'\1 \2',text)
    text=re.sub(r'\b([ABXY])(?=(?:removes|is|has|gives|at|versus))',r'\1 ',text)
    text=re.sub(r'\b(from|to|volume|signal|at|per|is|of|and|pH|DO|stock|nearest|removes|gains|versus|for|Control|nitrate|phosphate|salinity|turbidity)(?=\d)',r'\1 ',text)
    text=re.sub(r'\b(for|by|at|from)([ABXY])\b',r'\1 \2',text)
    text=re.sub(r'(?<=%)(?=(?:of|from|at|and|recovered)\b)', ' ',text)
    text=re.sub(r'\b(of|from|at|and)(?=\d)',r'\1 ',text)
    text=re.sub(r'(?<=\d)(?=(?:for|in|per|of)\b)',' ',text)
    text=re.sub(r'(?<=\d)(to|and|per)(?=\d)',r' \1 ',text)
    text=re.sub(r'([,;])(?=\S)',r'\1 ',text)
    text=re.sub(r'(?<!\d):(?=\S)',': ',text)
    text=text.replace('×',' × ')
    text=re.sub(r'[ \t]+',' ',text).strip()
    assert ''.join(before.split())==''.join(text.split()),'Copy formatting must change whitespace only'
    return text
