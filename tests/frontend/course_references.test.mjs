import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const source=readFileSync('app/static/app.js','utf8');
const fixture=readFileSync('tests/frontend/practice_figures.test.mjs','utf8');
const helpers=fixture.slice(fixture.indexOf('function makeElement'),fixture.indexOf('const session ='));
function boot(){const env=new Function('vm','source',helpers+';return boot();')(vm,source);vm.runInContext("state.user={id:1,role:'student'};state.events=[{id:61,slug:'rocks-and-minerals-b-2027',season:2027}];state.activeEventSlug=state.events[0].slug;state.courseReferenceKey='1:61:3';state.courseReferences=null;",env.context);env.element('course-reference-kind').value='specimens';env.element('course-reference-search').value='';return env;}

test('references load on demand, paginate and keep earlier work separate',async()=>{
 const {context,element}=boot();let calls=0;
 context.__api=async()=>{calls++;return [...Array.from({length:12},(_,i)=>({id:i+1,slug:'photo-lab-'+i,title:'Photo Lab: Mineral '+i,summary:'Diagnostic properties',progress:{status:'not_started'}})),{id:40,slug:'old-theory',title:'Earlier evidence',summary:'Saved study',progress:{status:'completed'}}];};
 vm.runInContext('api=__api',context);
  element('course-reference-section').open=false;
  await vm.runInContext('loadCourseReferences()',context);assert.equal(calls,0);
 element('course-reference-section').open=true;
 await vm.runInContext('loadCourseReferences()',context);assert.equal(calls,1);
 assert.equal(element('course-reference-status').textContent,'1–8 of 12 references');
 assert.equal((element('course-reference-list').innerHTML.match(/data-start-lesson=/g)||[]).length,8);
 vm.runInContext('state.courseReferencePage=1;renderCourseReferences()',context);
 assert.equal(element('course-reference-status').textContent,'9–12 of 12 references');assert.equal(element('course-reference-next').disabled,true);
 element('course-reference-kind').value='history';vm.runInContext('state.courseReferencePage=0;renderCourseReferences()',context);
 assert.equal(element('course-reference-status').textContent,'1–1 of 1 earlier lessons');assert.match(element('course-reference-list').innerHTML,/Previously completed/);
 await vm.runInContext('loadCourseReferences()',context);assert.equal(calls,1);
 element('course-reference-search').value='missing';vm.runInContext('renderCourseReferences()',context);assert.match(element('course-reference-status').textContent,/No matching/);
});

test('an earlier learner or event response cannot fill the current reference panel',async()=>{
 const {context,element}=boot();let resolve;context.__api=()=>new Promise(r=>resolve=r);
 element('course-reference-section').open=true;vm.runInContext('api=__api;globalThis.pending=loadCourseReferences()',context);
 vm.runInContext("state.courseReferenceKey='2:61:3';state.user.id=2",context);
 resolve([{id:9,title:'Earlier learner saved work',slug:'old',progress:{status:'completed'}}]);
 await vm.runInContext('pending',context);assert.equal(vm.runInContext('state.courseReferences',context),null);
});
