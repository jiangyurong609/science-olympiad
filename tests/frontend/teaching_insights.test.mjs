import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
const source = readFileSync('app/static/app.js', 'utf8');
const fixture = readFileSync('tests/frontend/practice_figures.test.mjs', 'utf8');
const helpers = fixture.slice(fixture.indexOf('function makeElement'), fixture.indexOf('const session ='));
const boot = () => new Function('vm', 'source', helpers + ';return boot();')(vm, source);

test('course history stays separate from the new core and is shareable',()=>{
 const {context,element}=boot();const data=studentFixture();
 data.lessons=[{id:1,title:'New core lesson',is_reference:false,learners:[],checkpoints:[]},{id:2,title:'Old saved lesson',is_reference:true,learners:[{status:'completed'}],checkpoints:[]}];context.__detail=data;
 context.location.hash='#insights/subjects/1/students/3?tab=courses';
 vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence()',context);
 let html=element('insights-detail').innerHTML;
 assert.match(html,/New core lesson/);assert.doesNotMatch(html,/Old saved lesson/);assert.match(html,/Earlier lessons \(1\)/);
 context.location.hash='#insights/subjects/1/students/3?tab=courses&collection=history';
 vm.runInContext('renderInsightEvidence()',context);html=element('insights-detail').innerHTML;
 assert.match(html,/Old saved lesson/);assert.doesNotMatch(html,/New core lesson/);
});

test('teacher summary links a weak topic to teaching and marks untested coverage',()=>{
 const {context,element}=boot();const data=studentFixture();
 data.topics=[{topic:'Groundwater and hydraulic head',graded:4,score_pct:25,assessment:'priority',lesson:{title:'Use head maps carefully',url:'/courses/2027/dynamic-planet-b-2027/lesson/fw-core-2027-head'}}];
 data.coverage=[{topic:'Karst processes and flow',graded:0,lesson:{title:'Karst',url:'/courses/2027/dynamic-planet-b-2027/lesson/fw-core-2027-karst'}}];
 context.__detail=data;context.location.hash='#insights/subjects/1/students/3';
 vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence()',context);
 const html=element('insights-detail').innerHTML;
 assert.match(html,/Study: Use head maps carefully/);assert.match(html,/0 of 1 topics have enough evidence/);assert.match(html,/Karst processes and flow: 0 graded answers/);
});

test('subject pages show one section at a time with shareable navigation',()=>{
  const {context,element}=boot();
  context.location.hash='#insights/subjects/1';
  context.__subject={event:{id:1,name:'Rocks',division:'B',season:2027},students:[{id:3,name:'Learner',lessons_completed:2,attempts:1}],lessons:[{id:4,title:'Properties',status:'published',version:1}],exams:[{id:5,title:'Paper',published:true,items:86,attempts:1}]};
  vm.runInContext('state.insightsDetail=__subject;renderInsightDetail()',context);
  let html=element('insights-detail').innerHTML;
  assert.match(html,/href="#insights\/subjects\/1\/students\/3"/);
  assert.doesNotMatch(html,/>Properties<|>Paper</);
  context.location.hash='#insights/subjects/1?tab=courses';
  vm.runInContext('renderInsightDetail()',context);
  html=element('insights-detail').innerHTML;
  assert.match(html,/href="#insights\/subjects\/1\/lessons\/4"/);
  assert.doesNotMatch(html,/>Learner<|>Paper</);
});

function studentFixture() {
  return {kind:'student',title:'<script>bad</script>',id:3,event_id:1,can_assign:true,
    summary:{earned:1,possible:2,score_pct:50,correct:0,graded:1,partial:1,incorrect:0,unanswered:0,pending:1,excluded:0},
    topics:[],guidance:'Generic guidance should not become a wall of text',attempts:[],lessons:[],assignments:[],questions:[]};
}
test('student overview stays compact; assignment form is a separate step',()=>{
  const {context,element}=boot();context.__detail=studentFixture();
  context.location.hash='#insights/subjects/1/students/3';
  vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence()',context);
  let html=element('insights-detail').innerHTML;
  assert.match(html,/1 \/ 2/);assert.match(html,/50%/);
  assert.doesNotMatch(html,/id="individual-assignment-form"|Generic guidance should/);
  assert.doesNotMatch(html,/<script>bad<\/script>/);assert.match(html,/&lt;script&gt;/);
  context.location.hash='#insights/subjects/1/students/3?tab=assignments';
  vm.runInContext('renderInsightEvidence()',context);
  html=element('insights-detail').innerHTML;
  assert.match(html,/data-preview-individual/);assert.match(html,/id="individual-assignment-submit" hidden/);
});
test('course checks distinguish retries and missing study time on their own tab',()=>{
  const {context,element}=boot();
  context.__detail={kind:'lesson',title:'Course',id:2,event_id:1,learners:[],time_note:'Active time not recorded',checkpoints:[{id:'c',version:1,prompt:'Scratch test',first_try_correct:0,answered:1,correct:1,exhausted:0,hint_used:1,explanation:'Resistance',choices:['A'],correct_index:0,responses:[]}]};
  context.location.hash='#insights/subjects/1/lessons/2?tab=checks';
  vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence()',context);
  const html=element('insights-detail').innerHTML;
  assert.match(html,/0 \/ 1 correct first try/);assert.match(html,/Correct after retry: 1/);assert.match(html,/Active time not recorded/);
});

test('Assignments distinguishes completed, grading pending, and active timed work',()=>{
  const {context,element}=boot();
  context.__rows=[{id:1,title:'Assigned review',assignment_kind:'individual',event_name:'Rocks',division:'B',
    status:'submitted',submitted:true,score:3,max_score:4,result_attempt_id:25,startable:true,question_count:2,
    duration_minutes:7,instructions:'Use scratch evidence.',exam_id:9},
    {id:2,title:'Pending written grade',assignment_kind:'individual',event_name:'Rocks',status:'submitted',
    submitted:true,score:null,result_attempt_id:26,startable:true,question_count:2,duration_minutes:7,exam_id:10}];
  vm.runInContext('state.studentAssignments=__rows;renderStudentAssignments()',context);
  const html=element('student-assignments-list').innerHTML;
  assert.match(html,/Completed/);assert.match(html,/Grading pending/);
  assert.match(html,/data-review-attempt="25"/);
  assert.match(html,/Use scratch evidence/);
  assert.match(html,/timer keeps running/);
  assert.equal(element('nav-assignment-count').textContent,1);
});

test('written-response feedback displays the actual missing rubric criterion and grader reasoning',()=>{
  const {context}=boot();
  context.__response={state:'partial',diagnostic:{rationale:'1 of 2 criteria credited.',criterion_credit:[1,0],criterion_rationales:['Correct observation.','The process was not explained.']}};
  context.__spec={rubric_criteria:['State the observation.','Explain the physical process.']};
  const html=vm.runInContext('insightGradingFeedback(__response,__spec)',context);
  assert.match(html,/1 of 2 criteria credited/);assert.match(html,/Needs work/);
  assert.match(html,/Explain the physical process/);assert.match(html,/The process was not explained/);
});

test('student review displays original figures, earned rubric parts and unanswered status',()=>{
  const {context,element}=boot();
  context.__rows=[{question_id:1,position:1,stem:'Explain hardness',your_answer:{text:'Scratch resistance'},
    answer_state:'partial',correct:false,scored:true,points_awarded:1,max_points:2,
    assets:[{url:'/static/media/test.svg',alt:'Original figure'}],presentation:{context:'Observed scratch test'},
    reference_answer:'Name and explain',rationale:'1 of 2 criteria credited',explanation:'Hardness measures scratch resistance.',
    grading_breakdown:[{label:'Criterion 1',points:1,max_points:1,criterion:'Name hardness',rationale:'Property identified'},
                       {label:'Criterion 2',points:0,max_points:1,criterion:'Explain evidence',rationale:'No comparison given'}]},
    {question_id:2,position:2,stem:'Skipped question',your_answer:{},answer_state:'unanswered',correct:false,scored:true,points_awarded:0,max_points:1}];
  vm.runInContext('state.answerKeyRows=__rows;renderAnswerKeyRows()',context);
  let html=element('answer-key-list').innerHTML;
  assert.match(html,/Original figure/);assert.match(html,/Observed scratch test/);
  assert.match(html,/Criterion 2: 0 \/ 1/);assert.match(html,/No comparison given/);
  assert.match(html,/Hardness measures scratch resistance/);
  assert.match(element('answer-key-summary').textContent,/1 partial.*1 unanswered/);
  element('answer-key-filter').value='unanswered';
  vm.runInContext('renderAnswerKeyRows()',context);
  html=element('answer-key-list').innerHTML;
  assert.match(html,/Skipped question/);assert.doesNotMatch(html,/Explain hardness/);
});

test('large student history renders ten questions and preserves selection across pages',()=>{
  const {context,element}=boot();const detail=studentFixture();
  detail.questions=Array.from({length:1003},(_,i)=>({response_id:i+1,question_id:i+1,assignable:true,stem:`Question ${i+1}`,position:i,state:'incorrect',possible:2,earned:0,topic:'Properties',responses:[],stats:detail.summary}));
  context.__detail=detail;context.location.hash='#insights/subjects/1/students/3?tab=questions';
  vm.runInContext('state.insightEvidence=__detail;insightWorkspace().selected.add(1);renderInsightEvidence()',context);
  let html=element('insights-detail').innerHTML;
  assert.equal((html.match(/<details class="insight-question"/g)||[]).length,10);
  assert.match(html,/1–10 of 1003/);assert.match(html,/Build assignment \(1\)/);
  context.location.hash='#insights/subjects/1/students/3?tab=questions&page=101';
  vm.runInContext('renderInsightEvidence()',context);html=element('insights-detail').innerHTML;
  assert.equal((html.match(/<details class="insight-question"/g)||[]).length,3);
  assert.match(html,/1001–1003 of 1003/);assert.match(html,/Build assignment \(1\)/);
  assert.doesNotMatch(html,/Question 999</);
  context.location.hash='#insights/subjects/1/students/3?tab=questions&status=selected';
  vm.runInContext('renderInsightEvidence()',context);html=element('insights-detail').innerHTML;
  assert.match(html,/Question 1</);assert.doesNotMatch(html,/Question 2</);
});

test('result review bounds long answer keys while preserving filter and page URLs',()=>{
  const {context,element}=boot();
  context.__rows=Array.from({length:86},(_,i)=>({position:i+1,stem:`Question ${i+1}`,answer_state:'incorrect',scored:true,points_awarded:0,max_points:1}));
  context.location.hash='#results/attempts/94?filter=missed&page=9';element('answer-key-filter').value='missed';
  vm.runInContext('state.reviewAttemptId=94;state.answerKeyRows=__rows;renderAnswerKeyRows()',context);
  assert.equal((element('answer-key-list').innerHTML.match(/<article/g)||[]).length,6);
  assert.match(element('answer-key-list').innerHTML,/Question 86/);
  assert.match(element('answer-key-pagination').innerHTML,/81–86 of 86/);
  assert.match(element('answer-key-pagination').innerHTML,/94\?filter=missed&amp;page=8|94\?filter=missed&page=8/);
});

test('deep links validate IDs and safely round-trip searches and filters',()=>{
  const {context}=boot();
  const url=vm.runInContext("insightUrl(61,'students',16,{tab:'questions',q:'cleavage & fracture',status:'partial',page:2})",context);
  context.__url=url;
  assert.equal(vm.runInContext('parseInsightRoute(__url).q',context),'cleavage & fracture');
  assert.equal(vm.runInContext('parseInsightRoute(__url).page',context),2);
  assert.equal(vm.runInContext("parseInsightRoute('#insights/subjects/-1')",context),null);
  assert.equal(vm.runInContext("parseInsightRoute('#insights/subjects/61/students/abc')",context),null);
});

test('missing topic tags never become a weakness recommendation',()=>{
  const {context,element}=boot();const detail=studentFixture();
  detail.topics=[{topic:'Topic not recorded',graded:757,score_pct:58.9,assessment:'priority'}];
  context.__detail=detail;context.location.hash='#insights/subjects/1/students/3';
  vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence()',context);
  assert.match(element('insights-detail').innerHTML,/757 graded answers have no recorded topic/);
  assert.doesNotMatch(element('insights-detail').innerHTML,/<strong>Topic not recorded/);
});

test('Enter on Cancel never confirms a destructive dialog and Tab stays inside it',async()=>{
  const {context,element}=boot();const keys=new Map(),clicks=new Map();
  const cancel=element('confirm-cancel'),ok=element('confirm-ok');
  context.document.addEventListener=(type,handler)=>keys.set(type,handler);
  context.document.removeEventListener=(type)=>keys.delete(type);
  for(const button of [cancel,ok]) {
    button.addEventListener=(type,handler)=>clicks.set(button.id,handler);
    button.removeEventListener=()=>{};
    button.focus=()=>{context.document.activeElement=button;};
  }
  const result=vm.runInContext("confirmDialog({title:'Retire assignment?'})",context);
  assert.equal(context.document.activeElement,cancel);
  let prevented=false;
  keys.get('keydown')({key:'Enter',preventDefault(){prevented=true;}});
  assert.equal(prevented,false,'native Enter must activate the focused Cancel button');
  keys.get('keydown')({key:'Tab',shiftKey:true,preventDefault(){}});
  assert.equal(context.document.activeElement,ok);
  keys.get('keydown')({key:'Tab',shiftKey:false,preventDefault(){}});
  assert.equal(context.document.activeElement,cancel);
  clicks.get('confirm-cancel')();
  assert.equal(await result,false);
  assert.equal(element('confirm-modal').hidden,true);
});

test('subject overview limits long catalogs and restores a shared search URL',()=>{
  const {context,element}=boot();
  context.__data={totals:{participating_students:2,active_students:6,events_reported:25},events:Array.from({length:25},(_,i)=>({event:{id:i+1,name:`Subject ${i+1}`,division:'B',season:2027,slug:`subject-${i+1}`},flags:[],issues:{open_challenges:0,open_remediation:0,missing_answer_keys:0},published:{lessons:1},participation:{students:1},lessons:{completions:0,in_progress:0},exams:{attempts:0,submitted:0,avg_score_pct:null},responses:{correct_pct:null,graded:0},questions:{total:0}}))};
  context.location.hash='#insights?page=3';
  vm.runInContext('state.insights=__data;renderContentInsights()',context);
  assert.equal((element('insights-rows').innerHTML.match(/<tr/g)||[]).length,5);
  assert.match(element('insights-overview-pagination').innerHTML,/21–25 of 25/);
  context.location.hash='#insights?q=Subject%2025';
  vm.runInContext('renderContentInsights()',context);
  assert.equal(element('insights-search').value,'Subject 25');
  assert.equal((element('insights-rows').innerHTML.match(/<tr/g)||[]).length,1);
  assert.match(element('insights-rows').innerHTML,/Subject 25/);
});

test('legacy instruction-prefixed topic labels display the saved station heading',()=>{
  const {context,element}=boot();
  context.__topic='50-minute, open-binder practice. Bring a binder and magnifier. Station 1: Fire and Melt: Igneous Rocks';
  assert.equal(vm.runInContext('insightTopicLabel(__topic)',context),'Station 1: Fire and Melt: Igneous Rocks');
  const detail=studentFixture();detail.topics=[{topic:context.__topic,graded:3,score_pct:100,assessment:'strength'}];
  detail.attempts=[{title:'Latest exam',score:95,max_score:100,exam_id:7,seconds:500}];context.__detail=detail;
  context.location.hash='#insights/subjects/1/students/3';
  vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence()',context);
  const html=element('insights-detail').innerHTML;
  assert.match(html,/<strong>Station 1: Fire and Melt: Igneous Rocks<\/strong>/);
  assert.doesNotMatch(html,/<strong>50-minute/);
  assert.ok(html.indexOf('Latest graded exam')<html.indexOf('Areas to review'));
  assert.equal(detail.topics[0].topic,context.__topic,'saved evidence and filter values stay unchanged');
});

test('individual question detail shows one complete answer with its actual feedback',()=>{
  const {context}=boot();
  context.__q={stem:'Explain weathering',position:8,exam_title:'Original paper',stats:{score_pct:50},
    choices:[],answer_spec:{rubric_criteria:['First criterion','Second criterion']},explanation:'Reference explanation',
    assets:[{url:'/static/media/test.svg',alt:'Original figure'}],
    wrong_answers:[{answer:'UNIQUE ORIGINAL ANSWER <script>',count:1}],
    responses:[{attempt_id:94,state:'partial',earned:1,possible:2,seconds:35,answer:{text:'UNIQUE ORIGINAL ANSWER <script>'},diagnostic:{rationale:'Missing second criterion',criterion_credit:[1,0]}}]};
  const html=vm.runInContext("insightQuestionMarkup(__q,0,{kind:'student'}, {selected:new Set()})",context);
  assert.equal((html.match(/UNIQUE ORIGINAL ANSWER/g)||[]).length,1);
  assert.doesNotMatch(html,/Most common missed responses|<script>/);
  assert.match(html,/Original figure/);assert.match(html,/Missing second criterion/);assert.match(html,/Second criterion/);
  assert.match(html,/1 \/ 2 points/);
});

test('an insight response arriving after a workspace change cannot replace the new view',async()=>{
  const {context,element}=boot();context.location.hash='#insights/subjects/61';
  vm.runInContext('api=()=>new Promise(resolve=>{globalThis.__finish=resolve;})',context);
  const pending=vm.runInContext('syncInsightRoute()',context);
  vm.runInContext("setContentTab('lessons',{updateRoute:false})",context);
  context.__finish({event:{id:61,name:'Rocks'},students:[],lessons:[],exams:[]});await pending;
  assert.doesNotMatch(element('insights-detail').innerHTML,/Subject progress/);
  assert.equal(vm.runInContext('state.contentTab',context),'lessons');
});

test('leaving a lesson preview returns to the root teacher workspace',()=>{
  const {context}=boot();const destinations=[];
  context.location.pathname='/courses/2027/rocks/lesson/hardness';
  context.history.pushState=(_state,_title,url)=>destinations.push(url);
  vm.runInContext('loadApplication=()=>Promise.resolve();setStudentView(false);setStudentView(true)',context);
  assert.deepEqual(destinations,['/#content','/#overview']);
});

test('opening a student overview requests its summary in parallel with subject navigation',async()=>{
  const {context,element}=boot();const calls=[];let finishSubject;
  const detail=studentFixture();detail.counts={attempts:38,lessons:64,questions:1121,assignments:0};
  context.location.hash='#insights/subjects/1/students/3';
  element('content-tabs').getBoundingClientRect=()=>({height:0});
  context.__api=path=>{
    calls.push(path);
    return path==='/content/insights/1' ? new Promise(resolve=>finishSubject=resolve) : Promise.resolve(detail);
  };
  vm.runInContext('api=__api',context);
  const pending=vm.runInContext('syncInsightRoute()',context);
  assert.deepEqual(calls,['/content/insights/1','/content/insights/1/students/3?section=overview']);
  finishSubject({event:{id:1,name:'Rocks',division:'B',season:2027},students:[],lessons:[],exams:[]});await pending;
  const html=element('insights-detail').innerHTML;
  assert.match(html,/Exams \(38\)/);assert.match(html,/Courses \(64\)/);
  context.location.hash='#insights/subjects/1/students/3?tab=questions';
  await vm.runInContext('syncInsightRoute()',context);
  assert.equal(calls.at(-1),'/content/insights/1/students/3?section=full');
  context.location.hash='#insights/subjects/1/students/3';await vm.runInContext('syncInsightRoute()',context);
  assert.equal(calls.length,3,'returning to the overview uses its separate cache');
});

test('a direct Insights page does not fetch the content review, media or people queues',async()=>{
  const {context,element}=boot();const calls=[];context.location.hash='#insights/subjects/1/students/3';
  const detail=studentFixture();element('content-tabs').getBoundingClientRect=()=>({height:0});
  context.__api=path=>{calls.push(path);return Promise.resolve(path==='/content/insights/1' ? {event:{id:1,name:'Rocks'},students:[],lessons:[],exams:[]} : detail);};
  vm.runInContext("state.user={id:1,role:'admin',full_name:'Teacher'};api=__api;configureRoleNavigation=()=> 'content';loadNotifications=()=>Promise.resolve()",context);
  await vm.runInContext('loadApplication()',context);await Promise.resolve();
  assert.deepEqual(calls,['/content/insights/1','/content/insights/1/students/3?section=overview']);
  assert.equal(vm.runInContext('state.staffWorkspaceLoaded',context),undefined);
});


test('bulk selection spans every filtered page and survives opening the assignment builder',()=>{
  const {context,element}=boot();const detail=studentFixture();
  detail.questions=Array.from({length:36},(_,i)=>({response_id:i+1,question_id:i+1,exam_id:478,exam_title:'B086',state:i===35?'correct':'partial',assignable:i!==34,stem:`Question ${i+1}`,position:i,stats:{score_pct:50},responses:[],max_points:2,earned:1}));
  detail.questions.push({response_id:99,exam_id:482,state:'incorrect',assignable:true,stem:'Other exam',position:1});
  context.__detail=detail;context.location.hash='#insights/subjects/1/students/3?tab=questions&exam=478&status=missed';
  vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence();selectInsightQuestions(insightWorkspace(),filteredInsightQuestions(__detail));renderInsightEvidence()',context);
  assert.match(element('insights-detail').innerHTML,/Select all eligible questions \(34\)/);
  assert.equal(vm.runInContext('insightWorkspace().selected.size',context),34);
  assert.equal(vm.runInContext('insightWorkspace().selected.has(99)',context),false);
  context.location.hash='#insights/subjects/1/students/3?tab=assignments';
  vm.runInContext('renderInsightEvidence()',context);
  assert.equal(vm.runInContext('selectedInsightQuestions().length',context),34);
  assert.match(element('insights-detail').innerHTML,/34 questions selected/);
});

test('bulk selection retains earlier choices, skips ineligible items and respects the server limit',()=>{
  const {context}=boot();context.__questions=Array.from({length:125},(_,i)=>({response_id:i+1,assignable:i!==1}));
  vm.runInContext('insightWorkspace().selected.add(500);selectInsightQuestions(insightWorkspace(),__questions)',context);
  assert.equal(vm.runInContext('insightWorkspace().selected.size',context),100);
  assert.equal(vm.runInContext('insightWorkspace().selected.has(500)',context),true);
  assert.equal(vm.runInContext('insightWorkspace().selected.has(2)',context),false);
});


test('refreshing the lightweight overview cannot discard the saved question selection',async()=>{
  const {context}=boot();const detail=studentFixture();context.__detail=detail;
  context.location.hash='#insights/subjects/1/students/3';
  context.fetch=async url=>({ok:true,status:200,json:async()=>String(url).includes('/students/')?detail:{event:{id:1,name:'Rocks',division:'B',season:2027}}});
  vm.runInContext('state.insightEvidence=__detail;insightWorkspace().selected.add(77)',context);
  await vm.runInContext('syncInsightRoute({refresh:true})',context);
  assert.equal(vm.runInContext('insightWorkspace().selected.has(77)',context),true);
});


test('exam history uses the lightweight payload and keeps review links usable',async()=>{
  const {context,element}=boot();const calls=[];const detail=studentFixture();
  detail.attempts=[{id:94,exam_id:478,title:'B086',score:110,max_score:375,seconds:3000,status:'submitted'}];
  detail.counts={attempts:1,lessons:64,questions:1121,assignments:0};
  context.location.hash='#insights/subjects/1/students/3?tab=exams';
  element('content-tabs').getBoundingClientRect=()=>({height:0});
  context.__api=path=>{calls.push(path);return Promise.resolve(path==='/content/insights/1'?{event:{id:1,name:'Rocks'},students:[],lessons:[],exams:[]}:detail);};
  vm.runInContext('api=__api',context);await vm.runInContext('syncInsightRoute()',context);
  assert.deepEqual(calls,['/content/insights/1','/content/insights/1/students/3?section=overview']);
  const html=element('insights-detail').innerHTML;
  assert.match(html,/110 \/ 375/);assert.match(html,/exam=478/);assert.match(html,/Latest answers/);
  context.location.hash='#insights/subjects/1/students/3';await vm.runInContext('syncInsightRoute()',context);
  assert.equal(calls.length,2,'overview and exam history share the small cached payload');
});

test('assignment selection includes each question once across source exams and retries',()=>{
 const {context,element}=boot();const detail=studentFixture();
 detail.questions=[
  {response_id:11,question_id:1,exam_id:8,state:'partial',assignable:true,position:1,stem:'Source answer',responses:[]},
  {response_id:21,question_id:1,exam_id:9,state:'incorrect',assignable:true,position:1,stem:'Same question elsewhere',responses:[]},
  {response_id:12,question_id:2,exam_id:8,state:'incorrect',assignable:true,position:2,stem:'Other question',responses:[]},
 ];
 detail.questions=detail.questions.map(q=>({...q,stats:{score_pct:0},possible:2,earned:0}));
 context.__detail=detail;context.location.hash='#insights/subjects/1/students/3?tab=questions&status=missed';
 vm.runInContext('state.insightEvidence=__detail;renderInsightEvidence();selectInsightQuestions(insightWorkspace(),filteredInsightQuestions(__detail));renderInsightEvidence()',context);
 assert.match(element('insights-detail').innerHTML,/Select all eligible questions \(2\)/);
 assert.equal(vm.runInContext('insightWorkspace().selected.size',context),2);
 assert.equal(vm.runInContext('insightWorkspace().selected.has(11) && insightWorkspace().selected.has(21)',context),false);
 context.location.hash='#insights/subjects/1/students/3?tab=questions&exam=9&status=missed';
 vm.runInContext('selectInsightQuestions(insightWorkspace(),filteredInsightQuestions(__detail))',context);
 assert.equal(vm.runInContext('insightWorkspace().selected.size',context),2);
});
