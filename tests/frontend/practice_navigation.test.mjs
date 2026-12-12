import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
const source=readFileSync('app/static/app.js','utf8');
const fixture=readFileSync('tests/frontend/practice_figures.test.mjs','utf8');
const helpers=fixture.slice(fixture.indexOf('function makeElement'),fixture.indexOf('const session ='));
const boot=()=>new Function('vm','source',helpers+';return boot();')(vm,source);
function setup(){
 const env=boot();
 vm.runInContext("state.user={id:1,role:'student',full_name:'Student'};state.events=[{id:61,slug:'rocks-and-minerals-b-2027',name:'Rocks and Minerals',season:2027,material_count:10}];state.activeEventSlug='rocks-and-minerals-b-2027';state.materials={materials:[],deferred:true};state.practiceSets=[{id:1}];state.lessons=[]",env.context);
 return env;
}
test('practice shows one section and loads sources only on request, once',async()=>{
 const {context,element}=setup();const calls=[];let resolve;
 context.__api=path=>{calls.push(path);return new Promise(r=>resolve=r);};
 vm.runInContext('api=__api;selectPracticeSection("exams",{updateUrl:false})',context);
 assert.equal(element('mock-exams-block').hidden,false);assert.equal(element('materials-block').hidden,true);assert.equal(element('practice-labs-block').hidden,true);assert.equal(calls.length,0);
 vm.runInContext('selectPracticeSection("drills",{updateUrl:false})',context);
 assert.equal(element('mock-exams-block').hidden,true);assert.equal(element('practice-labs-block').hidden,false);assert.equal(calls.length,0);
 vm.runInContext('selectPracticeSection("sources",{updateUrl:false});selectPracticeSection("sources",{updateUrl:false})',context);
 assert.deepEqual(calls,['/events/61/materials']);assert.equal(element('materials-block').hidden,false);
 // A slow source request must not pull students away from the exam list.
 vm.runInContext('selectPracticeSection("exams",{updateUrl:false})',context);resolve({materials:[]});await vm.runInContext('state.practiceMaterialsPending.promise',context);
 assert.equal(element('materials-block').hidden,true);assert.equal(element('mock-exams-block').hidden,false);
 vm.runInContext('selectPracticeSection("sources",{updateUrl:false})',context);assert.equal(calls.length,1);
});
test('sources failure stays retryable without blocking mock exams',async()=>{
 const {context,element}=setup();let calls=0;
 context.__api=async()=>{calls++;if(calls===1)throw Error('Temporary failure');return {materials:[]};};
 vm.runInContext('api=__api;selectPracticeSection("sources",{updateUrl:false})',context);await vm.runInContext('state.practiceMaterialsPending.promise',context);
 assert.equal(element('materials-retry').hidden,false);assert.match(element('materials-load-status').textContent,/Temporary failure/);
 await vm.runInContext('ensurePracticeSources()',context);assert.equal(calls,2);assert.equal(element('materials-retry').hidden,true);
});
test('practice boot skips source catalog and unnecessary Rocks course map',async()=>{
 const {context}=setup();const calls=[];
 context.location.hash='#practice?event=rocks-and-minerals-b-2027';
 context.__api=async path=>{calls.push(path);if(path==='/events')return [{id:61,slug:'rocks-and-minerals-b-2027',name:'Rocks',season:2027}];if(path.includes('/dashboard'))return {};return [];};
 vm.runInContext("api=__api;loadNotifications=()=>Promise.resolve();loadStudentAssignments=()=>Promise.resolve();updateDashboard=()=>{};renderSubjectShell=()=>{};configureRoleNavigation=()=> 'student'",context);
 await vm.runInContext('loadApplication()',context);
 assert(calls.includes('/exams?event_id=61'));assert(!calls.some(x=>x.includes('/materials')||x.includes('/courses/')));
});
