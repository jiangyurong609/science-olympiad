import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const source=readFileSync('app/static/app.js','utf8');
const fixture=readFileSync('tests/frontend/practice_figures.test.mjs','utf8');
const helpers=fixture.slice(fixture.indexOf('function makeElement'),fixture.indexOf('const session ='));
test('teacher learning preview cannot suggest withdrawn lessons outside the active map',()=>{
 const {context}=new Function('vm','source',helpers+';return boot();')(vm,source);
 context.__rows=[{id:1,title:'Withdrawn ocean lesson'},{id:2,title:'Current freshwater lesson'},{id:3,title:'Unlinked draft'}];
 context.__map={units:[{skills:[{lessons:[{id:2}]}]}]};
 const ids=vm.runInContext('courseCatalogLessons(__rows,__map).map(l=>l.id)',context);
 assert.deepEqual(Array.from(ids),[2]);
 assert.equal(vm.runInContext('courseCatalogLessons(__rows,null).length',context),3);
});
test('direct course hydration filters the featured lesson and header before rendering',()=>{
 const {context,element}=new Function('vm','source',helpers+';return boot();')(vm,source);
 vm.runInContext(`state.events=[{id:58,slug:'dynamic-planet-b-2027',season:2027,name:'Dynamic Planet',division:'B'}];state.activeEventSlug='dynamic-planet-b-2027';
 state.lessons=[{id:1,title:'Withdrawn ocean lesson',progress:{status:'not_started'}},{id:2,title:'Current freshwater lesson',progress:{status:'not_started'}}];
 state.courseMap={status:'unreviewed_practice',units:[{skills:[{lessons:[{id:2}]}]}]};renderSubjectShell();`,context);
 assert.equal(element('learn-duration').textContent,'1');
 assert.equal(element('featured-lesson-title').textContent,'Current freshwater lesson');
 assert.equal(vm.runInContext('state.lessons.length',context),1);
});
test('course completion follows saved lessons, independently of skill mastery and duplicate links',()=>{
  const {context,element}=new Function('vm','source',helpers+';return boot();')(vm,source);
  vm.runInContext(`
    state.events=[{slug:'rocks-and-minerals-b-2027',season:2027}];state.activeEventSlug=state.events[0].slug;
    const done={id:1,slug:'done',title:'Earlier lesson',is_primary:true,progress:{status:'completed'}};
    const fresh={id:2,slug:'fresh',title:'New application',is_primary:true,progress:{status:'not_started'}};
    state.courseMap={status:'unreviewed_practice',progress:{mastered_skills:1,total_skills:3,percent:33},units:[{
      id:1,title:'Evidence',summary:'Compare observations',assessments:[],skills:[
        {name:'Earlier',mastery:{level:'not_started'},lessons:[done]},
        {name:'New',mastery:{level:'mastered'},lessons:[fresh]},
        {name:'Shared evidence',mastery:{level:'not_started'},lessons:[done]}]
    }]};renderCourseMap();`,context);
  assert.equal(element('learn-progress-value').textContent,'50%');
  assert.equal(element('course-scope').textContent,'1 of 2 lessons complete');
  assert.match(element('course-unit-list').innerHTML,/1\/2 lessons/);
  assert.match(element('course-unit-list').innerHTML,/Lesson completed/);
  assert.doesNotMatch(element('course-unit-list').innerHTML,/skills mastered/);
});

test('outline jumps and Continue save the displayed destination for resume',async()=>{
 const {context}=new Function('vm','source',helpers+';return boot();')(vm,source);
 const writes=[];context.__api=async(path,options)=>{writes.push(JSON.parse(options.body));return {completed_block_ids:[]};};
 vm.runInContext(`api=__api;state.currentLesson={id:12,content:[{id:'intro',type:'opening',heading:'Start'},{id:'figure',type:'opening',heading:'Figure'},{id:'transfer',type:'opening',heading:'Apply'}],progress:{status:'in_progress',completed_block_ids:[],checkpoint_results:{}}};state.lessonSteps=null;state.lessonStepIndex=0;state.lessonBlockIndex=0;`,context);
 await vm.runInContext('goToLessonBlock(1)',context);
 assert.equal(writes.at(-1).current_block,1);
 assert.equal(vm.runInContext('state.lessonBlockIndex',context),1);
 await vm.runInContext('moveLesson(1)',context);
 assert.equal(writes.at(-1).current_block,2);
 assert.equal(vm.runInContext('state.lessonBlockIndex',context),2);
 await vm.runInContext('moveLesson(-1)',context);
 assert.equal(writes.at(-1).current_block,1);
});
