"""Concrete first-paper science findings and new multi-step tasks, retained before edit."""
import json,time
from pathlib import Path
F=Path('data/review/solar-2027');out=F/'exam-repair'
def load(name):
 p=F/'exam-drafts'/(name+'.json');x=json.load(open(p));(out/(name+'-before-precision-'+str(time.time_ns())+'.json')).write_bytes(p.read_bytes());return p,x
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def numeric(i,stem,key,explanation):i.update(stem=stem,answer=str(key),explanation=explanation,tolerance=0)
p,x=load('1-concept-conditions');i=x['draft']['items'][1]
i['stem']='World A has nine times the mass of World B but the same surface escape speed. Treat both as spherical, nonrotating bodies with negligible atmospheric drag. Which pair gives A’s radius and surface gravity relative to B’s?';i['choices']=['Radius 9 times; surface gravity one-ninth','Radius 3 times; surface gravity unchanged','Radius 9 times; surface gravity unchanged','Radius 3 times; surface gravity 3 times'];i['correct_index']=0;i['answer']=i['choices'][0];i['explanation']='Equal escape speed requires equal M/R, so nine times the mass requires nine times the radius. Surface gravity scales as M/R², giving 9/9²=1/9. The two gravity-related quantities have different radius dependences.';write(p,x)
p,x=load('1-math-radiation');i=x['draft']['items'][0]
numeric(i,'A modeled star expands to twice its original radius with unchanged uniform surface temperature and emissivity. A planet moves from distance d to 4d. Treat emission as isotropic and neglect intervening absorption. What is the new incident stellar flux at the planet divided by its original value? Give an exact terminating decimal.',0.25,'Stellar luminosity scales as R_star² at fixed temperature and emissivity, so it increases by4. The distance factor decreases incident flux by16. Thus F_new/F_old=4/16=1/4=0.25.');write(p,x)
p,x=load('1-math-dynamics');i=x['draft']['items'][0]
numeric(i,'Use the attached synthetic gravity table. Now imagine changing only the moon in configuration C to twice its tabulated mass, leaving all distances and primary masses unchanged. What is the resulting gravitational-force ratio F_C/F_A? Use F=GMm/r² and report an exact number.',4,'The original C-to-A force ratio is(64/4²)/(8/2²)=4/2=2. Doubling only moon C’s mass doubles that ratio to4. The change does not alter primary mass or center-to-center distance.')
i=x['draft']['items'][1];i['stem']='Use the attached synthetic gravity table. For equal-radius moons, define tidal gradient D proportional to M/r³, distinct from the gravitational constant G. Calculate D_C/D_B as an exact number.';i['explanation']='D_C/D_B=(64/4³)/(8/4³)=1/(1/8)=8. The moons have equal radii; no heating-power conclusion follows from this gradient ratio alone.'
i=x['draft']['items'][2];i['stem']=i['stem'].replace('Two objects orbit the same primary.','Two objects of negligible mass orbit the same dominant primary.');write(p,x)
p,x=load('1-math-chemistry');i=x['draft']['items'][0]
numeric(i,'An ideal-gas sample has pressure600kPa at300K. Its amount of gas stays fixed while temperature rises to450K and volume doubles. What is the new pressure in kPa? Give the exact result only.',450,'For fixed gas amount, P₂/P₁=(T₂/T₁)(V₁/V₂)=(450/300)/2=3/4. Thus P₂=600×3/4=450kPa.')
i=x['draft']['items'][1]
numeric(i,'For a reaction, k=A exp(−Ea/RT). Let T₁=400K, T₂=800K and Ea/R=800K. The pre-exponential factor also doubles: A₂=2A₁. For this stipulated calculation use e¹=3 exactly. What is k₂/k₁? Give the exact result only.',6,'k₂/k₁=(A₂/A₁)exp[(Ea/R)(1/T₁−1/T₂)]=2 exp[800(1/400−1/800)]=2e¹=6. Ea/R has units kelvin, so the exponential argument is dimensionless.');write(p,x)
# Add substantive sources needed by the actual claim, rather than a vague related URL.
rv='https://openstax.org/books/astronomy-2e/pages/21-4-planets-beyond-the-solar-system-search-and-discovery'
for paper in [1,2]:
 p,x=load(f'{paper}-math-measurement')
 for i in x['draft']['items']:
  if 'radial' in i['stem'].lower()or 'minimum mass'in i['answer'].lower():
   i['science_sources']=list(dict.fromkeys([*i['science_sources'],rv]))
 write(p,x)
 p,x=load(f'{paper}-written-synthesis');i=x['draft']['items'][0];i['science_sources']=list(dict.fromkeys([*i['science_sources'],'https://openstax.org/books/astronomy-2e/pages/10-4-the-geology-of-mars','https://openstax.org/books/astronomy-2e/pages/10-5-water-and-life-on-mars']));write(p,x)
p,x=load('1-visual-saturn');i=x['draft']['items'][2];i['stem']=i['stem'].replace('with the supplied Titan observations','with the established observation that Titan has methane- and ethane-rich surface lakes and seas');write(p,x)
# Keep prose readable after concise hand derivations.
for name in ['1-math-chemistry','1-math-dynamics','1-math-radiation']:
 p=F/'exam-drafts'/(name+'.json');x=json.load(open(p));raw=json.dumps(x,ensure_ascii=False)
 for before,after in {'pressure600kPa':'pressure 600 kPa','at300K':'at 300 K','to450K':'to 450 K','400K':'400 K','800K':'800 K','450kPa':'450 kPa','by4':'by 4','by16':'by 16','to4':'to 4','is(64':'is (64','doubling':'doubling'}.items():raw=raw.replace(before,after)
 write(p,json.loads(raw))
