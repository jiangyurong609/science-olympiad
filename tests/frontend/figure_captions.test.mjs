import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
const source = readFileSync('app/static/app.js', 'utf8');
const fixture = readFileSync('tests/frontend/practice_figures.test.mjs', 'utf8');
const helpers = fixture.slice(fixture.indexOf('function makeElement'), fixture.indexOf('const session ='));
const boot = () => new Function('vm', 'source', helpers + ';return boot();')(vm, source);

test('exam figures show processing context, source and license with natural dimensions and escaped captions', () => {
  const { context } = boot();
  context.assets = [{ url: '/static/photo.jpg', width: 1024, height: 512,
    label: 'Europa composite', note: 'False color <not chemistry>', attribution: 'NASA/JPL',
    attribution_url: 'https://science.nasa.gov/photojournal/', license: 'Agency use policy',
    license_url: 'https://www.jpl.nasa.gov/jpl-image-use-policy/' }];
  const html = vm.runInContext('renderQuestionAssets(assets)', context);
  assert.match(html, /width="1024" height="512"/);
  assert.match(html, /<strong>Europa composite<\/strong>/);
  assert.match(html, /False color &lt;not chemistry&gt;/);
  assert.match(html, /NASA\/JPL/);
  assert.match(html, /href="https:\/\/science.nasa.gov\/photojournal\/"/);
  assert.match(html, /href="https:\/\/www.jpl.nasa.gov\/jpl-image-use-policy\/"/);
  assert.doesNotMatch(html, /<not chemistry>/);
});
