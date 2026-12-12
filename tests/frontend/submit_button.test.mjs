// Regression: the Submit button is one element shared by every exam in a page session.
// After a successful submit it used to stay disabled ("Submitting…"), so every later exam in the
// same session could not be submitted: the click did nothing and sent no request.
//
// Runs the real app/static/app.js against a minimal stubbed page:  node --test tests/frontend
import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
// APP_JS lets a reviewer point the test at another copy (e.g. the pre-fix file) to see it fail.
const source = readFileSync(process.env.APP_JS || path.join(here, '../../app/static/app.js'), 'utf8');
process.on('unhandledRejection', () => {});

function makeElement(id) {
  const store = {
    id, dataset: {}, style: {}, children: [], textContent: '', innerHTML: '', hidden: false, disabled: false, value: '',
    classList: { toggle() {}, add() {}, remove() {}, contains: () => false },
    querySelectorAll: () => [], querySelector: () => makeElement('q'), closest: () => null,
    addEventListener() {}, removeEventListener() {}, focus() {}, setAttribute() {}, removeAttribute() {},
    appendChild() {}, append() {}, remove() {}, insertAdjacentHTML() {}, scrollIntoView() {},
  };
  return new Proxy(store, { get: (t, p) => (p in t ? t[p] : (typeof p === 'symbol' ? undefined : () => undefined)), set: (t, p, v) => { t[p] = v; return true; } });
}

function boot(routes) {
  const elements = new Map();
  const calls = [];
  const saves = [];
  const events = {};
  const element = id => { if (!elements.has(id)) elements.set(id, makeElement(id)); return elements.get(id); };
  const storage = () => { const m = new Map(); return { getItem: k => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k) }; };
  const document = { getElementById: element, querySelector: () => makeElement('q'), querySelectorAll: () => [], addEventListener(name, handler) { events[name] = handler; }, body: makeElement('body'), documentElement: makeElement('html'), createElement: () => makeElement('c'), hidden: false };
  const window = { addEventListener() {}, removeEventListener() {}, scrollTo() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), location: { hash: '', href: 'http://t/', origin: 'http://t', pathname: '/' }, history: { replaceState() {}, pushState() {} }, open() {} };
  const fetch = async (url, options = {}) => {
    const method = options.method || 'GET';
    calls.push(`${method} ${url}`);
    if (method === 'PUT' && /\/responses$/.test(url)) saves.push(JSON.parse(options.body));
    const handler = routes(method, String(url).replace(/^\/api/, ''));
    const status = handler?.status ?? 200;
    return { ok: status < 400, status, json: async () => handler?.body ?? {} };
  };
  const context = vm.createContext({
    document, window, location: window.location, history: window.history, fetch, console, localStorage: storage(), sessionStorage: storage(), navigator: { onLine: true, userAgent: 'node' },
    crypto: { randomUUID: () => `uuid-${Math.random().toString(16).slice(2)}` },
    setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, requestAnimationFrame: () => 0,
    URL, URLSearchParams, FormData: class {}, Intl, Date, Math, JSON, Map, Set, Promise, Object, Array, Number, String, Error, Symbol,
    IntersectionObserver: class { observe() {} disconnect() {} }, ResizeObserver: class { observe() {} disconnect() {} },
    Notification: undefined, performance: { now: () => 0 }, confirm: () => true,
  });
  window.document = document; context.window = window; context.self = window;
  vm.runInContext(source, context, { filename: 'app.js' });
  return { context, calls, element, saves, events, document };
}

const exam = id => ({
  attempt_id: 100 + id, title: `Exam ${id}`, release_label: 'x', deadline_at: new Date(Date.now() + 3_600_000).toISOString(),
  questions: [{ id: 1, position: 1, stem: 'q', type: 'multiple_choice', options: ['a', 'b'], saved_answer: null }],
  accommodation_applied: false, time_multiplier: 1, restored_response_count: 0,
});

test('Submit works for a second exam in the same page session', async () => {
  const routes = (method, url) => {
    let m;
    if ((m = url.match(/^\/exams\/(\d+)\/start$/))) return { body: exam(Number(m[1])) };
    if (/\/responses$/.test(url)) return { body: { saved: true, duplicate: false } };
    if (/\/submit$/.test(url)) return { body: { id: 1, status: 'remediation_open', score: 1, max_score: 1 } };
    if (/\/review$/.test(url)) return { body: { attempt: { status: 'remediation_open', score: 1, max_score: 1 }, challengeable_items: [], remediation_cases: [] } };
    if (/\/answers$/.test(url)) return { body: { items: [] } };
    return { body: {} };
  };
  const { context, calls, element } = boot(routes);
  const run = code => vm.runInContext(code, context);
  run("state.user = { id: 7 }; state.token = 't'; state.authConfig = { provider: 'local' };");

  for (const examId of [1, 2]) {
    await run(`startExam(${examId})`);
    assert.equal(run('state.attempt'), 100 + examId, `exam ${examId} started`);
    run("state.answers[1] = 0; state.sequences[1] = 0;");
    const before = calls.filter(c => /\/submit$/.test(c)).length;
    await run('submitExam()');
    const submits = calls.filter(c => /\/submit$/.test(c)).length - before;
    assert.equal(submits, 1, `exam ${examId}: clicking Submit sent exactly one submit request`);
    assert.equal(element('submit-exam').disabled, false, `exam ${examId}: Submit button is usable again`);
  }
});

test('a submitted pending grade is never displayed as zero or strong work', async () => {
  const { context, element } = boot((method, url) => {
    if (/\/review$/.test(url)) return { body: { attempt: { id: 7, status: 'submitted', score: null, max_score: 129 }, challengeable_items: [], remediation_cases: [] } };
    if (/\/answers$/.test(url)) return { body: { questions: [{ position: 8, stem: 'Read the graph', grading_pending: true, scored: false, correct: null, your_answer: { text: 'My explanation' } }] } };
    return { body: {} };
  });
  await vm.runInContext('loadReview(7, {score:0,max_score:129})', context);
  assert.equal(element('score-percent').textContent, 'Pending');
  assert.match(element('score').textContent, /answers are saved/);
  assert.match(element('answer-key-list').innerHTML, /Grading pending/);
  assert.match(element('remediation-list').innerHTML, /not marked wrong/);
  assert.doesNotMatch(element('remediation-list').innerHTML, /Strong Work/);
  assert.equal(element('retry-grading').hidden, false);
});

test('timing saves time after the last edit, visited blanks and excludes hidden-tab time', async () => {
  const { context, saves, events, document } = boot((method, url) => {
    if (/\/responses$/.test(url)) return { body: { saved: true } };
    if (/\/submit$/.test(url)) return { body: { id: 777, score: 1, max_score: 2 } };
    if (/\/review$/.test(url)) return { body: { attempt: { id: 777, score: 1, max_score: 2, status: 'scored' }, challengeable_items: [], remediation_cases: [] } };
    return { body: {} };
  });
  const run = code => vm.runInContext(code, context);
  run(`let clock = 100000; Date = class extends Date { static now() { return clock; } };
    state.user = {id:7}; state.token='t'; state.authConfig={provider:'local'};
    state.attempt=777; state.examClientSession='pilot';
    state.exam={title:'Pilot',deadline_at:new Date(clock+3000000).toISOString(),questions:[{id:1},{id:2}]};
    state.answers={1:'An explanation'}; state.sequences={}; state.questionTimes={1:0,2:0};
    state.currentQuestion=0; state.questionEnteredAt=clock;
    clock+=12000; goToQuestion(1);`);
  await run('Promise.all([...state.saveInflight.values()])');
  assert.equal(saves.at(-1).question_id, 1);
  assert.equal(saves.at(-1).time_spent_seconds, 12);
  run('clock+=5000'); document.hidden = true; events.visibilitychange();
  run('clock+=60000'); document.hidden = false; events.visibilitychange();
  run('clock+=3000');
  await run('submitExam(true)');
  const blank = saves.findLast(p => p.question_id === 2);
  assert.equal(blank.time_spent_seconds, 8);
  assert.equal(blank.answer.text, '');
  assert.equal(blank.client_metadata.timing_version, 'visible-dwell-v2');
  assert.equal(saves.findLast(p => p.question_id === 1).time_spent_seconds, 12);
});

test('results show a session reference the coach can record without developer tools', async () => {
  const { context, element } = boot(() => ({body:{}}));
  vm.runInContext(`state.resultsHistory=[{attempt_id:77,exam_id:1,exam_title:'Pilot Paper',event:'Dynamic Planet',
    submitted_at:'2026-10-23T12:00:00Z',status:'submitted',score:null,max_score:129,ratio:null,open_fixes:0}]`, context);
  await vm.runInContext('loadResultsHistory()', context);
  assert.match(element('results-history-list').innerHTML, /Attempt #77/);
  assert.match(element('results-history-list').innerHTML, /Grading pending/);
});

test('a rolled-back API can save the answer without the additive timing marker', async () => {
  let request = 0;
  const { context, saves } = boot((method, url) => {
    if (/\/responses$/.test(url) && ++request === 1) return {status:422,body:{detail:'Unsupported client metadata'}};
    return {body:{saved:true}};
  });
  vm.runInContext(`state.user={id:7};state.token='t';state.authConfig={provider:'local'};
    state.attempt=777;state.exam={questions:[{id:1}]};state.currentQuestion=0;
    state.questionEnteredAt=null;state.answers={1:'My answer'};state.sequences={};state.questionTimes={1:12};`, context);
  await vm.runInContext('saveAnswer(1)', context);
  assert.equal(saves.length, 2);
  assert.equal(saves[1].answer.text, 'My answer');
  assert.equal(saves[1].idempotency_key, saves[0].idempotency_key);
  assert.equal(saves[1].client_metadata.timing_version, undefined);
  assert.equal(vm.runInContext('Object.keys(readOfflineQueue()).length', context), 0);
});
