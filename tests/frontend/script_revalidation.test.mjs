import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const section=readFileSync('infra/aws/entrypoint.yaml','utf8').split('  ScriptRevalidation:')[1].split('  Web:')[0];
const code=section.split('      FunctionCode: |\n')[1].split('\n').map(line=>line.replace(/^        /,'')).join('\n');
function handle(uri,cache){const c={};vm.createContext(c);vm.runInContext(code,c);return c.handler({request:{uri},response:{statusCode:200,headers:cache?{'cache-control':{value:cache}}:{}}});}
test('login script is revalidated after a rolling deployment',()=>{assert.equal(handle('/static/app.js').headers['cache-control'].value,'no-cache, max-age=0, must-revalidate');});
test('private API response keeps its no-store policy',()=>{assert.equal(handle('/api/auth/me','no-store').headers['cache-control'].value,'no-store');});
test('other static assets retain their original cache policy',()=>{assert.equal(handle('/static/font.woff2','public,max-age=86400').headers['cache-control'].value,'public,max-age=86400');});
