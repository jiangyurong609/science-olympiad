import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {webcrypto,createHash} from 'node:crypto';
function setup(){
 const storage=new Map(),calls=[];const source=readFileSync('app/static/app.js','utf8');
 const state={authConfig:{provider:'cognito',cognito_domain:'https://login.example.com',cognito_client_id:'client'}};
 const context={state,crypto:webcrypto,TextEncoder,URLSearchParams,Uint8Array,Date,JSON,Math,Error,Promise,btoa:value=>Buffer.from(value,'binary').toString('base64'),
 sessionStorage:{setItem:(k,v)=>storage.set(k,v),getItem:k=>storage.get(k),removeItem:k=>storage.delete(k)},localStorage:{setItem:(k,v)=>storage.set(k,v),getItem:k=>storage.get(k),removeItem:k=>storage.delete(k)},
 location:{origin:'https://study.example.com',pathname:'/',search:'',hash:'',assign:url=>calls.push(url)},history:{replaceState:()=>calls.push('clean-url')},
 $:()=>({addEventListener:()=>{}}),fetch:async()=>{calls.push('token-request');return{ok:true,json:async()=>({access_token:'fresh',expires_in:900})};}};
 vm.createContext(context);vm.runInContext(source.slice(source.indexOf('function offlineStoragePrefix'),source.indexOf('function readOfflineQueue')),context);vm.runInContext(source.slice(source.indexOf('function resetIncompatibleAuthSession'),source.indexOf('let guardianApprovalToken')),context);
 return{context,storage,calls};
}
test('hosted login uses unique state and S256 PKCE without sending a password',async()=>{
 const{context:c,storage,calls}=setup();await c.startCognitoSignIn();const pending=JSON.parse(storage.get('cognitoPending'));const target=new URL(calls[0]);
 assert.equal(target.searchParams.get('state'),pending.nonce);assert.equal(target.searchParams.get('code_challenge_method'),'S256');
 assert.equal(target.searchParams.get('code_challenge'),createHash('sha256').update(pending.verifier).digest('base64url'));
 assert.equal(target.searchParams.get('redirect_uri'),'https://study.example.com/');assert.equal(target.searchParams.has('password'),false);
});
test('a mismatched or expired callback cannot exchange an authorization code',async()=>{
 for(const expired of[false,true]){
  const{context:c,storage,calls}=setup();storage.set('cognitoPending',JSON.stringify({nonce:'expected',created:Date.now()-(expired?3600000:0)}));
  c.location.search='?code=secret-code&state='+(expired?'expected':'wrong');
  await assert.rejects(c.resumeCognitoSignIn(),/could not be verified/);assert.equal(calls.includes('token-request'),false);assert.equal(storage.has('cognitoPending'),false);
 }
});
test('concurrent API requests share one token refresh',async()=>{
 const{context:c,calls}=setup();Object.assign(c.state,{token:'expired',refreshToken:'refresh',tokenExpiresAt:0});
 await Promise.all([c.refreshCognitoTokenIfNeeded(),c.refreshCognitoTokenIfNeeded()]);assert.equal(calls.filter(x=>x==='token-request').length,1);assert.equal(c.state.token,'fresh');
});
test('logout clears local credentials, revokes tokens and ends the hosted login session',()=>{
 const{context:c,storage,calls}=setup();const source=readFileSync('app/static/app.js','utf8');
 c.localStorage.removeItem=k=>storage.delete(k);c.document={};c.clearInterval=()=>{};c.closeTutor=()=>{};c.showSection=()=>{};
 Object.assign(c,{insightEvidenceRequest:0,staffWorkspacePromise:null,insightSubjects:new Map(),insightRecords:new Map(),insightWorkspaces:new Map(),activeInsightHash:''});
 let revoke;c.fetch=(url,options)=>{revoke={url,options};return Promise.resolve({ok:true});};
 Object.assign(c.state,{token:'access',refreshToken:'refresh',user:{id:1}});storage.set('token','access');storage.set('user','profile');
 vm.runInContext(source.slice(source.indexOf('function clearAuth()'),source.indexOf('function firebaseErrorMessage')),c);c.clearAuth();
 assert.equal(c.state.token,null);assert.equal(storage.has('token'),false);assert.equal(storage.has('user'),false);
 assert.equal(revoke.options.keepalive,true);assert.equal(revoke.options.body.get('token'),'refresh');
 const logout=new URL(calls.at(-1));assert.equal(logout.pathname,'/logout');assert.equal(logout.searchParams.get('logout_uri'),'https://study.example.com/');assert.equal(logout.searchParams.get('client_id'),'client');
});
test('returning visitors are signed out of an incompatible dataset without deleting saved answers',()=>{
 const{context:c,storage}=setup();Object.assign(c.state,{token:'old-google-token',user:{id:16},refreshToken:'old-refresh'});
 storage.set('token','old-google-token');storage.set('user','old-user');storage.set('firebaseRefreshToken','old-refresh');storage.set('fieldstone:offline-exam:16:94','saved answer');
 c.resetIncompatibleAuthSession();assert.equal(c.state.token,null);assert.equal(c.state.user,null);assert.equal(storage.has('token'),false);
 assert.equal(storage.get('fieldstone:offline-exam:16:94'),'saved answer');
});
test('a current Cognito session remains signed in',()=>{
 const{context:c,storage}=setup();storage.set('authSessionClient','client');Object.assign(c.state,{token:'current',user:{id:1}});
 c.resetIncompatibleAuthSession();assert.equal(c.state.token,'current');assert.equal(c.state.user.id,1);
});
test('fresh exam cache keys cannot collide with previous student or attempt IDs',()=>{
 const{context:c}=setup();Object.assign(c.state,{user:{id:16},attempt:94});assert.equal(c.offlineStorageKey(),'fieldstone:client:offline-exam:16:94');
 c.state.authConfig={provider:'firebase'};assert.equal(c.offlineStorageKey(),'fieldstone:offline-exam:16:94');
});

test('Google button bypasses the hosted password screen while retaining PKCE and state',async()=>{
 const{context:c,storage,calls}=setup();c.state.authConfig.cognito_google_enabled=true;
 await c.startCognitoSignIn('Google');const target=new URL(calls[0]);const pending=JSON.parse(storage.get('cognitoPending'));
 assert.equal(target.searchParams.get('identity_provider'),'Google');
 assert.equal(target.searchParams.get('code_challenge_method'),'S256');
 assert.equal(target.searchParams.get('state'),pending.nonce);
});
test('Google stays unavailable until the provider is configured; email still works',async()=>{
 const{context:c,calls}=setup();await assert.rejects(c.startCognitoSignIn('Google'),/not available/);assert.equal(calls.length,0);
 await c.startCognitoSignIn();assert.equal(new URL(calls[0]).searchParams.has('identity_provider'),false);
});

test('Firebase migration clears old login state while retaining current AWS offline answers',()=>{
 const{context:c,storage}=setup();c.state.authConfig={provider:'firebase',firebase_project_id:'project',auth_dataset_id:'client'};
 Object.assign(c.state,{token:'cognito-token',user:{id:16}});storage.set('authSessionClient','client');storage.set('token','cognito-token');storage.set('fieldstone:client:offline-exam:16:94','saved');
 c.resetIncompatibleAuthSession();assert.equal(c.state.token,null);assert.equal(storage.get('fieldstone:client:offline-exam:16:94'),'saved');
});
test('the restored Firebase login retains the same current AWS offline-answer namespace',()=>{
 const{context:c}=setup();Object.assign(c.state,{user:{id:16},attempt:94});const original=c.offlineStorageKey();
 c.state.authConfig={provider:'firebase',firebase_project_id:'project',auth_dataset_id:'client'};assert.equal(c.offlineStorageKey(),original);
});
test('a Firebase session bound to the current database remains signed in',()=>{
 const{context:c,storage}=setup();c.state.authConfig={provider:'firebase',firebase_project_id:'project',auth_dataset_id:'client'};
 Object.assign(c.state,{token:'firebase-token',user:{id:16}});storage.set('authSessionBinding','firebase:project:client');
 c.resetIncompatibleAuthSession();assert.equal(c.state.token,'firebase-token');
});
