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

test('exam figures keep their original aspect ratio and readable full width', () => {
  const css = readFileSync(path.join(here, '../../app/static/theme.css'), 'utf8');
  const rule = css.match(/\.question-figure img\s*\{([^}]+)\}/)[1];
  assert.match(rule, /height: auto/);
  assert.match(rule, /max-height: none/);
  assert.match(rule, /max-width: 800px/);
});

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

test('a lesson checkpoint renders its evidence beside its choices without leaking a key', () => {
  const { context } = boot();
  context.__block = { id: 'map-check', heading: 'Read the map', question: 'Which way does water flow?',
    choices: ['North', 'South'], images: [{ url: '/static/media/training/map.png',
      alt: 'Contour map with labeled elevations', attribution: 'Original figure', license: 'Project-owned' }] };
  const html = vm.runInContext('state.currentLesson = {progress:{checkpoint_results:{}}}; renderCheckpointBlock(__block)', context);
  assert.match(html, /src="\/static\/media\/training\/map\.png"/);
  assert.match(html, /Contour map with labeled elevations/);
  assert.match(html, /Original figure · Project-owned/);
  assert.match(html, /North/);
  assert.doesNotMatch(html, /Answer:|correct_index/);
});

test('guided reading preserves PDF page targets and refuses executable links', () => {
  const { context } = boot();
  context.__reading = { heading: 'Read', body: 'Chapter 7', resources: [
    { title: 'Handbook', url: '/static/media/dynamic-planet-2027-reading/study-handbook.pdf#page=29' },
    { title: '<bad>', url: 'javascript:alert(1)' },
  ] };
  const html = vm.runInContext('renderReadingBlock(__reading)', context);
  assert.match(html, /http:\/\/t\/static\/media\/dynamic-planet-2027-reading\/study-handbook\.pdf#page=29/);
  assert.match(html, /&lt;bad&gt;/);
  assert.doesNotMatch(html, /javascript:/);
});

test('reference browsing hides absent formats and paginates a large article library', () => {
  const { context } = boot();
  context.__materials = Array.from({length:212}, (_,i) => ({source_id:i, title:`Water reference ${i}`, publisher:'U.S. Geological Survey', purpose:'fact_grounding', url:`https://usgs.gov/water/${i}`}));
  const catalog = vm.runInContext('resourceCatalog(__materials, {group:"practice", page:99}, "dynamic-planet-b-2027")', context);
  assert.deepEqual(Array.from(catalog.groups, g => g.key), ['article']);
  assert.equal(catalog.group, 'article');
  assert.equal(catalog.count, 212);
  assert.equal(catalog.page, 18);
  assert.equal(catalog.items.length, 8);
});

test('reference search and topic browsing combine, with agency sources first', () => {
  const { context } = boot();
  context.__materials = [
    {title:'Darcy law', publisher:'Wikipedia contributors'},
    {title:'Darcy groundwater flow', publisher:'U.S. Geological Survey'},
    {title:'River flooding', publisher:'U.S. Geological Survey'},
    {title:'Training', url:'https://example.org/guide.pdf'},
    {title:'Video', purpose:'official_video'},
  ];
  const catalog = vm.runInContext('resourceCatalog(__materials, {group:"article", query:"Darcy", topic:"groundwater"}, "dynamic-planet-b-2027")', context);
  assert.equal(catalog.count, 2);
  assert.equal(catalog.items[0].publisher, 'U.S. Geological Survey');
  assert.equal(catalog.topic, 'groundwater');
  assert.deepEqual(Array.from(catalog.groups, g => g.key), ['guide','article','video']);
  assert.equal(vm.runInContext('resourceCatalog(__materials, {group:"article",query:"no such topic"}).count', context), 0);
});

test('reference cards use reading labels and escape titles; empty labs stay out of the page', () => {
  const { context, element } = boot();
  context.__materials = [{source_id:1, title:'Water <script>', publisher:'USGS', purpose:'fact_grounding', has_text:true, url:'https://usgs.gov/water'}];
  vm.runInContext('state.practiceSection="sources"; state.materials={materials:__materials}; renderMaterials(); state.practiceSets=[]; renderPracticeLab();', context);
  assert.equal(element('practice-material-count').textContent, 1);
  assert.equal(element('materials-block').hidden, false);
  const html = element('materials-list').innerHTML;
  assert.match(html, /Read article/);
  assert.match(html, /Read saved copy/);
  assert.match(html, /Water &lt;script&gt;/);
  assert.doesNotMatch(html, /Fact grounding|Transcript|chars|<script>/i);
  assert.doesNotMatch(element('materials-controls').innerHTML, /Tests &|Videos|>All</);
  assert.equal(element('practice-labs-block').hidden, true);
  assert.equal(element('practice-labs-metric').hidden, true);
  const index = readFileSync(path.join(here, '../../app/static/index.html'), 'utf8');
  assert.ok(index.indexOf('id="mock-exams-block"') < index.indexOf('id="materials-block"'));
});

test('guided practice offers visible primary course lessons and hides archived or absent lessons', () => {
  const { context, element } = boot();
  context.__course = {units:[
    {title:'Accounting for Water', skills:[{lessons:[{id:1, is_primary:true, title:'Water cycle', slug:'water-cycle', progress:{status:'completed'}}]}]},
    {title:'Groundwater', skills:[{lessons:[{id:2, is_primary:true, title:'Darcy <law>', slug:'darcy', progress:{status:'in_progress'}},{id:3,title:'Archived duplicate'}]}]},
    {title:'Unavailable unit', skills:[{lessons:[{id:99,title:'Hidden draft'}]}]},
  ]};
  vm.runInContext('state.practiceSection="guided"; state.activeEventSlug="dynamic-planet-b-2027"; state.courseMap=__course; state.lessons=[{id:1},{id:2}]; renderGuidedPractice();', context);
  assert.equal(element('guided-practice-block').hidden, false);
  assert.match(element('guided-practice-unit').innerHTML, /value="1" selected/);
  assert.doesNotMatch(element('guided-practice-unit').innerHTML, /Unavailable unit/);
  assert.match(element('guided-practice-lessons').innerHTML, /Darcy &lt;law&gt;/);
  assert.match(element('guided-practice-lessons').innerHTML, /data-start-lesson="2"/);
  assert.match(element('guided-practice-lessons').innerHTML, /Resume lesson/);
  assert.doesNotMatch(element('guided-practice-lessons').innerHTML, /Archived duplicate|Hidden draft/);
  vm.runInContext('state.practiceCourseUnit="0"; renderGuidedPractice();', context);
  assert.match(element('guided-practice-lessons').innerHTML, /Review lesson/);
  assert.match(element('guided-practice-lessons').innerHTML, /data-start-lesson="1"/);
  vm.runInContext('state.lessons=[]; renderGuidedPractice();', context);
  assert.equal(element('guided-practice-block').hidden, true);
});

test('lesson figures offer enlargement and safe source and license links', () => {
  const {context}=boot();
  context.__images=[{url:'/static/media/tissue.jpg',alt:'Tissue',attribution:'CoRus13',license:'CC BY-SA 4.0',source_url:'https://commons.wikimedia.org/wiki/File:Tissue.jpg',license_url:'https://creativecommons.org/licenses/by-sa/4.0/'}];
  const html=vm.runInContext('renderLessonImages(__images)',context);
  assert.match(html,/href="\/static\/media\/tissue.jpg"[^>]*>Open full-size figure/);
  assert.match(html,/href="https:\/\/commons.wikimedia.org\/wiki\/File:Tissue.jpg"/);
  assert.match(html,/href="https:\/\/creativecommons.org\/licenses\/by-sa\/4.0\/"/);
  context.__images=[{url:'javascript:alert(1)',source_url:'javascript:alert(1)',license_url:'javascript:alert(1)',attribution:'<script>bad</script>'}];
  const rejected=vm.runInContext('renderLessonImages(__images)',context);
  assert.doesNotMatch(rejected,/javascript:|<script>/);
});
