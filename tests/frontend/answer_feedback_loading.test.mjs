import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const source=readFileSync('app/static/app.js','utf8');
const fixture=readFileSync('tests/frontend/practice_figures.test.mjs','utf8');
const helpers=fixture.slice(fixture.indexOf('function makeElement'),fixture.indexOf('const session ='));
function boot(){return new Function('vm','source',helpers+';return boot();')(vm,source);}

test('answer feedback shows loading and a retry action if the request fails',async()=>{
 const {context,element}=boot();let reject;
 context.__api=()=>new Promise((resolve,no)=>reject=no);
 vm.runInContext('api=__api;state.reviewAttemptId=106;globalThis.pending=renderAnswerKey(106)',context);
 assert.equal(element('answer-key-panel').hidden,false);
 assert.match(element('answer-key-summary').textContent,/Loading your answers/);
 reject(new Error('Temporary service failure'));await vm.runInContext('pending',context);
 assert.equal(element('answer-key-panel').hidden,false);
 assert.match(element('answer-key-summary').textContent,/submission is saved/);
 assert.match(element('answer-key-list').innerHTML,/Retry answer feedback/);
 assert.equal(element('answer-key-filter').disabled,false);
});

test('a late answer-key response cannot replace a different attempt',async()=>{
 const {context,element}=boot();let resolve;
 context.__api=()=>new Promise(yes=>resolve=yes);
 vm.runInContext('api=__api;state.reviewAttemptId=106;globalThis.pending=renderAnswerKey(106)',context);
 vm.runInContext('state.reviewAttemptId=107',context);element('answer-key-summary').textContent='New attempt feedback';
 resolve({questions:[{position:1,stem:'Old attempt private feedback'}]});await vm.runInContext('pending',context);
 assert.equal(element('answer-key-summary').textContent,'New attempt feedback');
 assert.doesNotMatch(element('answer-key-list').innerHTML,/Old attempt/);
});
