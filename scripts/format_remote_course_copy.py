"""Whitespace-only science copy formatting, retaining every non-whitespace character."""
import re
from scripts.repair_remote_course_evidence import repair

def readable(s):
 old=s
 s=re.sub(r'(?<=[a-z])(?=\d)',' ',s)
 s=re.sub(r'(?<=\d)(?!e[+-]?\d)(?=[a-z])',' ',s)
 s=re.sub(r'(?<=\d)(?=[A-Z][a-z])',' ',s)
 s=re.sub(r'(?<=\d)(?=(?:cells?|years?|m(?:²|³)?|ha|land|non-|Forest|Built|of|to|and)\b)',' ',s)
 s=re.sub(r'\b(from|to|over|of|between|each|the|only|has|change|in|all|through|are)(?=\d)',r'\1 ',s)
 s=re.sub(r'(?<=%)(?=[A-Za-z])',' ',s)
 s=re.sub(r'(?<=\d)(?=non-|Built|Forest)',' ',s)
 s=re.sub(r'\b(Area|Site|Target|Return|Option|Date)([A-Z])\b',r'\1 \2',s)
 for a,b in [('carriedTM','carried TM'),('carriedETM','carried ETM'),('carryOLI','carry OLI'),('separateTIRS','separate TIRS'),('DivisionB','Division B')]:s=s.replace(a,b)
 s=s.replace('×',' × ')
 s=re.sub(r'[ \t]+',' ',s).strip()
 assert ''.join(old.split())==''.join(s.split())
 return s

def format_draft(d):
 d['summary']=readable(d['summary'])
 for c in d['cards']:c['title']=readable(c['title']);c['body']=readable(c['body'])
 for k in ['prompt']:d['worked_example'][k]=readable(d['worked_example'][k]);d['transfer'][k]=readable(d['transfer'][k])
 d['worked_example']['steps']=[readable(x)for x in d['worked_example']['steps']];d['transfer']['criteria']=[readable(x)for x in d['transfer']['criteria']]
 for c in d['checks']:
  c['question']=readable(c['question']);c['choices']=[readable(s)for s in c['choices']];c['explanation']=readable(c['explanation'])
if __name__=='__main__':
 from scripts.build_remote_sensing_course import SOURCES
 for s in SOURCES:repair(s,format_draft)
