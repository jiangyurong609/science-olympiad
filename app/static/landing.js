/* Public previews contain no student data and make no approval or outcome claims. */
(() => {
  const root = document.getElementById('auth');
  if (!root) return;
  const brand=document.querySelector('.brand');
  const syncHomeLink=()=>brand.setAttribute('href',root.hidden?'#overview':'/');
  syncHomeLink();new MutationObserver(()=>{syncHomeLink();if(!root.hidden)renderPublicRoute();}).observe(root,{attributes:true,attributeFilter:['hidden']});
  const courses = {
    'rocks-and-minerals-b-2027': {name:'Rocks & Minerals',description:'Learn to identify specimens, compare their properties, and explain the geological evidence. Build your knowledge, then practice applying it under the clock.',topics:['Identify minerals using several properties','Read rock textures and formation evidence','Apply your reasoning in timed practice']},
    'dynamic-planet-b-2027': {name:'Dynamic Planet',description:'Study Earth’s fresh waters, from flowing rivers and groundwater to lakes, wetlands, and the evidence they leave behind.',topics:['Trace the freshwater system','Work with maps, measurements, and calculations','Connect processes to unfamiliar exam evidence']},
    'meteorology-b-2027': {name:'Meteorology',description:'Learn the science of severe weather and storms. Read weather data, connect observations to mechanisms, and explain your conclusions.',topics:['Read observations, radar, and vertical profiles','Explain storm development and hazards','Interpret unfamiliar weather data under time pressure']},
    'anatomy-and-physiology-b-2027': {name:'Anatomy & Physiology',description:'Study the respiratory, digestive, and immune systems for the 2027 Division B event.',topics:['Respiratory anatomy and physiology','Digestion, absorption, and organ function','Innate and adaptive immune responses']},
    'heredity-b-2027': {name:'Heredity',topics:['Connect inheritance to genetic mechanisms','Interpret genetic evidence','Practice solving problems and explaining results']},
    'disease-detectives-b-2027': {name:'Disease Detectives',topics:['Investigate patterns of disease','Interpret study designs and outbreak data','Calculate and explain measures of association']},
    'solar-system-b-2027': {name:'Solar System',topics:['Learn the current event’s astronomy','Interpret observations and scientific evidence','Apply concepts in written practice']},
    'water-quality-b-2027': {name:'Water Quality',topics:['Study marine and estuary systems','Interpret water-quality evidence','Prepare for the written and practical components']},
    'remote-sensing-b-2027': {name:'Remote Sensing',topics:['Understand remotely sensed observations','Read images, scales, and data','Support conclusions with evidence']},
    'botany-b-2027': {name:'Botany',topics:['Connect plant structure and function','Interpret biological observations','Apply concepts to unfamiliar problems']},
    'circuit-lab-b-2027': {name:'Circuit Lab',topics:['Understand electrical quantities and circuits','Read circuit diagrams and calculate results','Prepare for practical work with real equipment']},
    'crime-busters-b-2027': {name:'Crime Busters',topics:['Learn identification methods and their limits','Interpret evidence in context','Prepare for supervised laboratory practice']},
    'food-science-b-2027': {name:'Food Science',topics:['Connect food properties to scientific processes','Interpret measurements and experimental evidence','Prepare for written and practical work']},
    'codebusters-b-2027': {name:'Codebusters',topics:['Learn cipher-solving methods','Practice accurate decoding','Build speed through timed problem solving']},
  };
  const featured = new Set(['rocks-and-minerals-b-2027','dynamic-planet-b-2027','meteorology-b-2027']);
  const list = document.getElementById('public-other-events');
  Object.entries(courses).filter(([slug]) => !featured.has(slug)).forEach(([slug,course]) => {
    const a = document.createElement('a');a.href=`/courses/2027/${slug}`;a.textContent=course.name;list.append(a);
  });
  function renderPublicRoute() {
    const match=location.pathname.match(/^\/courses\/2027\/([^/]+)\/?$/);
    const course=match && courses[match[1]];
  if (course) {
    document.getElementById('auth-heading').textContent=course.name;
    document.getElementById('public-kicker').textContent='2027 Science Olympiad · Division B course';
    document.getElementById('public-description').textContent=course.description || `Explore ${course.name} study materials, practice applying the science, and review your answers. Review status is shown on each course and exam.`;
    const primary=document.getElementById('public-primary');primary.href='#account';primary.dataset.publicRegister='';primary.replaceChildren(document.createTextNode('Start studying '),Object.assign(document.createElement('span'),{textContent:'→'}));
    document.querySelector('.public-fieldbook').setAttribute('aria-labelledby','public-course-preview-title');
    document.getElementById('public-demo').hidden=true;document.getElementById('public-course-preview').hidden=false;
    document.getElementById('public-sample-label').textContent='Your course at a glance';
    document.getElementById('public-course-preview-title').textContent='Understand. Practice. Review.';
    const ol=document.getElementById('public-preview-list');ol.replaceChildren();course.topics.forEach(title=>{const li=document.createElement('li');li.textContent=title;ol.append(li);});
    const selected=document.getElementById('public-selected-event');selected.textContent=`Selected event: ${course.name}. Your course opens after sign-in.`;selected.hidden=false;
    document.title=`${course.name} · 2027 Science Olympiad · Fieldstone`;
  } else {
    document.getElementById('auth-heading').innerHTML='Learn the science.<br><em>Put it to the test.</em>';
    document.getElementById('public-kicker').textContent='2027 Science Olympiad · Division B';
    document.getElementById('public-description').textContent='Focused courses, timed practice, and feedback that helps you understand what to work on next.';
    const primary=document.getElementById('public-primary');primary.href='#public-events';delete primary.dataset.publicRegister;primary.innerHTML='Find your event <span aria-hidden="true">→</span>';
    document.getElementById('public-demo').hidden=false;document.getElementById('public-course-preview').hidden=true;
    document.querySelector('.public-fieldbook').setAttribute('aria-labelledby','public-sample-heading');document.getElementById('public-sample-label').textContent='A practice sample';
    document.getElementById('public-selected-event').hidden=true;document.title='Fieldstone — Science Olympiad Study Lab';
  }
  }
  renderPublicRoute();
  window.addEventListener("popstate",()=>{if(!root.hidden)renderPublicRoute();});
  root.addEventListener('click',event=>{
    const action=event.target.closest('[data-public-register],[data-public-login]');if(!action)return;
    event.preventDefault();document.getElementById(action.hasAttribute('data-public-register')?'register-tab':'login-tab').click();
    history.replaceState(null,'',`${location.pathname}${location.search}#account`);
    const target=document.querySelector('#auth .auth-panel');target.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
  });
  document.getElementById('public-demo-form').addEventListener('submit',event=>{
    event.preventDefault();const value=new FormData(event.currentTarget).get('sample-discharge');if(value===null)return;
    const feedback=document.getElementById('public-demo-feedback');feedback.textContent=(value==='0.8'?'Correct. ':'Start with the cross-sectional area. ')+'Discharge = area × mean velocity = (2 m × 0.5 m) × 0.8 m/s = 0.8 m³/s. This example assumes a uniform rectangular cross-section.';feedback.hidden=false;
  });
})();
