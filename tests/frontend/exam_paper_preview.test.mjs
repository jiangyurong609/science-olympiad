import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';

const source = readFileSync('app/static/app.js', 'utf8');
const fixture = readFileSync('tests/frontend/practice_figures.test.mjs', 'utf8');
const helpers = fixture.slice(fixture.indexOf('function makeElement'), fixture.indexOf('const session ='));
const boot = () => new Function('vm', 'source', helpers + ';return boot();')(vm, source);

test('an ungraded paper card opens the paper and never offers a timed start', () => {
  const { context, element } = boot();
  context.__exam = { id: 474, title: 'B086 Paper', event: 'Rocks and Minerals', question_count: 86,
    duration_minutes: 50, release_class: 'ungraded_paper_preview', release_label: 'Ungraded Paper Preview',
    startable: false, paper_preview_url: '/static/papers/rocks-and-minerals-b086/index.html' };
  vm.runInContext('state.exams=[__exam];state.resultsHistory=[];renderExams();', context);
  const html = element('exam-list').innerHTML;
  assert.match(html, /href="\/static\/papers\/rocks-and-minerals-b086\/index.html"/);
  assert.match(html, />Open paper</);
  assert.match(html, /Untimed/);
  assert.match(html, /ungraded and saves no responses/);
  assert.doesNotMatch(html, /data-start-exam|Start Exam|50 min/);
});

test('a hostile preview URL is never made into a link', () => {
  const { context, element } = boot();
  context.__exam = { id: 1, title: 'Bad link', event: 'Test', question_count: 1, duration_minutes: 50,
    release_class: 'ungraded_paper_preview', release_label: 'Ungraded Paper Preview', startable: false,
    paper_preview_url: 'javascript:alert(1)' };
  vm.runInContext('state.exams=[__exam];state.resultsHistory=[];renderExams();', context);
  const html = element('exam-list').innerHTML;
  assert.doesNotMatch(html, /javascript:|>Open paper</);
  assert.match(html, /Held For Review/);
});

test('a saved source paper uses the standard timed Start Exam card', () => {
  const { context, element } = boot();
  context.__exam = { id: 474, title: 'B086 Past Paper', event: 'Rocks and Minerals', question_count: 86,
    duration_minutes: 50, release_class: 'source_paper_practice', release_label: 'Past Paper Practice',
    startable: true, paper_preview_url: null };
  vm.runInContext('state.exams=[__exam];state.resultsHistory=[];renderExams();', context);
  const html = element('exam-list').innerHTML;
  assert.match(html, /data-start-exam="474"/);
  assert.match(html, /Start Exam/);
  assert.match(html, /50 min/);
  assert.doesNotMatch(html, />Open paper</);
});

test('held source questions are labeled Not scored in the normal runner', () => {
  const { context, element } = boot();
  context.__questions = [{id: 1, stem: 'Original question', points: 4, scored: false,
    scoring_note: 'Your answer is saved but this item is not scored.', question_type: 'short_answer', assets:[], choices:[]}];
  vm.runInContext('state.exam={questions:__questions};state.currentQuestion=0;state.answers={};state.confidences={};renderExamQuestions();', context);
  assert.match(element('exam-form').innerHTML, /4 original points · Not scored/);
  assert.match(element('exam-form').innerHTML, /Your answer is saved but this item is not scored/);
});

test('the corrected edition offers a scored Start Exam and displays repaired data without an unscored warning', () => {
  const { context, element } = boot();
  context.__exam={id:900,title:'B086 Corrected Practice',event:'Rocks and Minerals',question_count:86,duration_minutes:50,release_class:'source_paper_practice',release_label:'Past Paper Practice',startable:true,corrected_edition:true};
  vm.runInContext('state.exams=[__exam];state.resultsHistory=[];renderExams();',context);
  assert.match(element('exam-list').innerHTML,/86 scored questions and 375 points/);
  assert.doesNotMatch(element('exam-list').innerHTML,/Items marked Not scored/);
  context.__questions=[{id:5,stem:'Use the table.',points:6,scored:true,question_type:'short_answer',assets:[],choices:[],presentation:{context:'Illustrative practice records',table:{headers:['Rock','Q (%)'],rows:[['A','5'],['B','20']]}}}];
  vm.runInContext('state.exam={questions:__questions};state.currentQuestion=0;state.answers={};state.confidences={};renderExamQuestions();',context);
  assert.match(element('exam-form').innerHTML,/<table>/);
  assert.match(element('exam-form').innerHTML,/Q \(%\)/);
  assert.doesNotMatch(element('exam-form').innerHTML,/Not scored|does not count toward/);
});
