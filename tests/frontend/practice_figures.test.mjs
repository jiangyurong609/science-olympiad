// The Speed-ID and Station labs put a specimen photograph on a practice item. The runner used to draw only
// the prompt, the evidence tiles and the choices, so a photo item would have shown a question about an image
// that never appeared. This runs the real app.js and checks the item markup carries the photo, its credit and
// licence, and an alt text that does not name the specimen.
//
//   node --test tests/frontend
import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const source = readFileSync(path.join(here, '../../app/static/app.js'), 'utf8');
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

function boot() {
  const elements = new Map();
  const element = id => { if (!elements.has(id)) elements.set(id, makeElement(id)); return elements.get(id); };
  const storage = () => { const m = new Map(); return { getItem: k => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k) }; };
  const document = { getElementById: element, querySelector: () => makeElement('q'), querySelectorAll: () => [], addEventListener() {}, body: makeElement('body'), documentElement: makeElement('html'), createElement: () => makeElement('c'), hidden: false };
  const window = { addEventListener() {}, removeEventListener() {}, scrollTo() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), location: { hash: '', href: 'http://t/', origin: 'http://t', pathname: '/' }, history: { replaceState() {}, pushState() {} }, open() {} };
  const fetch = async () => ({ ok: true, status: 200, json: async () => ({}) });
  const context = vm.createContext({
    document, window, location: window.location, history: window.history, fetch, console, localStorage: storage(), sessionStorage: storage(), navigator: { onLine: true, userAgent: 'node' },
    crypto: { randomUUID: () => 'uuid' },
    setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, requestAnimationFrame: () => 0,
    URL, URLSearchParams, FormData: class {}, Intl, Date, Math, JSON, Map, Set, Promise, Object, Array, Number, String, Error, Symbol,
    IntersectionObserver: class { observe() {} disconnect() {} }, ResizeObserver: class { observe() {} disconnect() {} },
    Notification: undefined, performance: { now: () => 0 }, confirm: () => true,
  });
  window.document = document; context.window = window; context.self = window;
  vm.runInContext(source, context, { filename: 'app.js' });
  return { context, element };
}

const session = item => ({
  session_id: 1, status: 'in_progress', mode: 'study', score: 0, current_index: 0, total_items: 1,
  practice_set: { id: 1, title: 'Speed-ID', unreviewed: true }, current_item: item,
});

test('a practice item with figures draws each photo with its credit and licence', () => {
  const { context, element } = boot();
  const item = {
    id: 'speed-id-1-a-1', prompt: 'Identify the rock or mineral shown.', property_profile: [],
    figures: [{ url: '/static/media/rocks-and-minerals-b-practice/0084b980f85a20e28691.jpg', alt: 'Unlabeled specimen photograph', label: '', credit: 'Photo: Jane Roe', license: 'CC BY-SA 4.0' }],
    choices: ['Galena', 'Silver'],
  };
  context.__session = session(item);
  vm.runInContext('state.practiceSession = __session; renderPracticeItem();', context);
  const html = element('practice-item').innerHTML;
  assert.match(html, /<img src="[^"]*rocks-and-minerals-b-practice\/0084b980f85a20e28691\.jpg"/);
  assert.match(html, /alt="Unlabeled specimen photograph"/);
  assert.match(html, /Photo: Jane Roe · CC BY-SA 4\.0/);
  assert.match(html, /Galena/);
});

test('a station item labels each photo with its specimen letter and nothing else', () => {
  const { context, element } = boot();
  const figures = ['A', 'B'].map(l => ({ url: `/static/media/rocks-and-minerals-b-practice/${l.repeat(20).toLowerCase().replace(/[g-z]/g, 'a')}.jpg`, alt: `Specimen 1${l}`, label: `Specimen 1${l}`, credit: 'Photo: X', license: 'CC0' }));
  context.__session = session({ id: 's1', prompt: 'Which ONE of the specimens 1A, 1B is harder than quartz?', property_profile: [], figures, choices: ['Specimen 1A', 'Specimen 1B'] });
  vm.runInContext('state.practiceSession = __session; renderPracticeItem();', context);
  const html = element('practice-item').innerHTML;
  assert.equal((html.match(/<figure>/g) || []).length, 2);
  assert.match(html, /<strong>Specimen 1A<\/strong>/);
  assert.match(html, /alt="Specimen 1B"/);
});

test('an item without figures renders exactly as before and the credit is escaped', () => {
  const { context, element } = boot();
  context.__session = session({ id: 'q1', prompt: 'Plain question', property_profile: [{ label: 'Streak', value: 'white' }], choices: ['a', 'b'] });
  vm.runInContext('state.practiceSession = __session; renderPracticeItem();', context);
  assert.doesNotMatch(element('practice-item').innerHTML, /<figure>/);
  const { context: c2, element: e2 } = boot();
  c2.__session = session({ id: 'q2', prompt: 'p', property_profile: [], figures: [{ url: '/static/media/x.jpg', alt: 'a', credit: '<script>alert(1)</script>', license: 'CC0' }], choices: ['a', 'b'] });
  vm.runInContext('state.practiceSession = __session; renderPracticeItem();', c2);
  assert.doesNotMatch(e2('practice-item').innerHTML, /<script>/);
});
