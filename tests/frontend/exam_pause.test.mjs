// Save & Exit pauses the clock, a second click cannot crash the leave path, and an attempt whose
// time has run out is offered as "See your result" / "Start again", never as "Resume".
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


const attempt = (extra = {}) => ({ attempt_id: 5, deadline_at: new Date(Date.now() + 1_800_000).toISOString(),
  started_at: new Date().toISOString(), paused: false, expired: false, remaining_seconds: 1800, ...extra });
const card = open_attempt => ({ id: 1, event: 'E', event_id: 5, title: 'Paper', release_class: 'machine_practice',
  release_label: 'AI Practice', question_count: 3, duration_minutes: 50, startable: true, open_attempt });

function running(pausable = true, routes = () => ({ body: {} })) {
  const booted = boot((method, url) => {
    if (/\/pause$/.test(url)) return { body: { id: 5, paused: true, remaining_seconds: 1500 } };
    if (/\/responses$/.test(url)) return { body: { saved: true } };
    return routes(method, url);
  });
  const run = code => vm.runInContext(code, booted.context);
  run(`confirmDialog = async () => true;
    state.user = {id:7}; state.token='t'; state.authConfig={provider:'local'};
    state.attempt = 5; state.examClientSession = 'sess-1';
    state.exam = {title:'Paper', pausable: ${pausable}, deadline_at: new Date(Date.now()+1800000).toISOString(), questions:[{id:1},{id:2}]};
    state.answers = {1: 0}; state.sequences = {}; state.questionTimes = {1: 5, 2: 0}; state.currentQuestion = 0;`);
  return { ...booted, run };
}

test('Save & Exit flushes every answer first and only then pauses the clock', async () => {
  const { run, calls } = running(true);
  await run('exitExam()');
  const pause = calls.findIndex(c => /\/attempts\/5\/pause$/.test(c));
  const lastSave = calls.map((c, i) => (/\/responses$/.test(c) ? i : -1)).filter(i => i >= 0).at(-1);
  assert.ok(pause >= 0, 'a pause request was sent');
  assert.ok(lastSave >= 0 && lastSave < pause, 'the pause came after the last save (a paused attempt refuses saves)');
  assert.equal(run('state.exam'), null);
  assert.equal(run('state.attempt'), null);
});

test('a paper that cannot be paused leaves without a pause request', async () => {
  const { run, calls } = running(false);
  await run('exitExam()');
  assert.equal(calls.filter(c => /\/pause$/.test(c)).length, 0);
  assert.equal(run('state.exam'), null);
});

test('a second click on Save & Exit, or one after the exam is gone, does not throw', async () => {
  const { run, calls } = running(true);
  const first = run('exitExam()');
  await run('exitExam()');            // while the first is still in flight
  await first;
  await run('exitExam()');            // after state.exam is null: used to be "reading \'questions\'" of null
  assert.equal(calls.filter(c => /\/pause$/.test(c)).length, 1, 'the clock is paused exactly once');
});

test('a pause that fails still leaves, and says the clock was not paused', async () => {
  const { run, element } = running(true);
  const noPause = boot((method, url) => (/\/pause$/.test(url)
    ? { status: 409, body: { detail: 'Exam time expired; attempt was automatically submitted' } }
    : { body: { saved: true } }));
  const r = code => vm.runInContext(code, noPause.context);
  r(`confirmDialog = async () => true; state.user={id:7}; state.token='t'; state.authConfig={provider:'local'};
     state.attempt=5; state.examClientSession='s'; state.exam={pausable:true,questions:[{id:1}]};
     state.answers={1:0}; state.sequences={}; state.questionTimes={1:1}; state.currentQuestion=0;`);
  await r('exitExam()');
  assert.equal(r('state.exam'), null, 'the student is not trapped in the exam');
  assert.match(noPause.element('toast').textContent, /could not be paused/);
});

test('an expired open attempt is offered as a result, not a resume', () => {
  const { run, element } = running(true);
  run(`state.exams = [${JSON.stringify(card(attempt({ expired: true, remaining_seconds: 0 })))}]; renderExams();`);
  const html = element('exam-list').innerHTML;
  assert.match(html, /data-collect-result="5"/);
  assert.match(html, /Start again/);
  assert.doesNotMatch(html, /Resume Exam/);
  assert.match(html, /Time ran out/);
});

test('a paused attempt shows the time left, a running one the live clock', () => {
  const { run, element } = running(true);
  run(`state.exams = [${JSON.stringify(card(attempt({ paused: true, remaining_seconds: 754 })))}]; renderExams();`);
  assert.match(element('exam-list').innerHTML, /Paused[^<]*12 min 34s left/);
  assert.match(element('exam-list').innerHTML, /Resume Exam/);
  run(`state.exams = [${JSON.stringify(card(attempt()))}]; renderExams();`);
  assert.match(element('exam-list').innerHTML, /Attempt in progress/);
});

test('when the clock has run out and the server already graded the attempt, the page collects the result and stops retrying', async () => {
  let saves = 0;
  const booted = boot((method, url) => {
    if (/\/responses$/.test(url)) { saves += 1; return { status: 409, body: { detail: 'Exam time expired; attempt was automatically submitted' } }; }
    if (/\/submit$/.test(url)) return { body: { id: 5, status: 'remediation_open', score: 3, max_score: 6 } };
    return { body: {} };
  });
  const run = code => vm.runInContext(code, booted.context);
  run(`state.user={id:7}; state.token='t'; state.authConfig={provider:'local'};
    state.attempt=5; state.examClientSession='s'; state.exam={title:'P',pausable:true,deadline_at:new Date(Date.now()-1000).toISOString(),questions:[{id:1}]};
    state.answers={1:0}; state.sequences={}; state.questionTimes={1:5}; state.currentQuestion=0;
    loadReview = async (id, result) => { state.reviewed = result.status; };
    startTimer = () => { state.timerRestarted = true; };`);
  await run('submitExam(true)');
  assert.equal(run('state.reviewed'), 'remediation_open', 'the student is shown the graded result');
  assert.ok(!run('state.timerRestarted'), 'the clock is not restarted, which used to re-fire the auto-submit forever');
  assert.equal(run('state.submitting'), false);
  assert.ok(booted.calls.some(c => /POST .*\/attempts\/5\/submit$/.test(c)), 'the result is collected through the idempotent submit');
  assert.equal(saves, 1, 'no save is retried after the server said time expired');
});

test('strict countdown uses server time and monotonic elapsed time despite device clock changes', () => {
  const { run, context, element } = running(false);
  let elapsed = 0;
  context.performance.now = () => elapsed;
  run(`state.exam.strict_timer=true; state.exam.deadline_at='2026-11-29T06:50:00Z';
       startTimer(state.exam.deadline_at, '2026-11-29T06:00:00Z');`);
  assert.equal(element('timer').textContent, '50:00');
  elapsed = 123400;
  assert.equal(run('examRemainingMilliseconds()'), 2876600);
  const originalNow = Date.now;
  try { run(`Date.now = () => 0; startTimer(state.exam.deadline_at);`); }
  finally { Date.now = originalNow; }
  assert.equal(element('timer').textContent, '47:57');
  elapsed = 3000000;
  assert.equal(run('examRemainingMilliseconds()'), 0);
});

test('returning to a strict exam synchronizes with the server clock', async () => {
  const { run, calls, events } = running(false, (method, url) => /\/clock$/.test(url)
    ? {body:{attempt_id:5,status:'in_progress',expired:false,deadline_at:'2026-11-29T06:50:00Z',server_now:'2026-11-29T06:10:00Z'}}
    : {body:{}});
  run(`state.exam.strict_timer=true;`);
  await events.visibilitychange();
  await Promise.resolve();
  assert.ok(calls.some(call => call === 'GET /api/attempts/5/clock'));
});
