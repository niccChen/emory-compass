const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
function api() {
  const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/api.ts'), 'utf8'),
    { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
  const module = { exports: {} };
  new Function('exports', 'module', source)(module.exports, module);
  return module.exports;
}
const expired = { ok: false, status: 409, json: async () => ({ detail: { code: 'search_session_expired', message: 'Session expired' } }) };

test('expired compare restores once and sends identical query and selected IDs with new session', async () => {
  const service = api(), requests = [];
  global.fetch = async (url, options) => {
    requests.push(JSON.parse(options.body));
    return requests.length === 1 ? expired : { ok: true, json: async () => ({ session_id: 'fresh', answer: 'Compared' }) };
  };
  let restores = 0;
  const result = await service.searchWithRecovery('Compare those', 'old', { action: 'compare', selected_record_ids: ['a','b'] }, async () => { restores++; return 'fresh'; }, () => true);
  assert.equal(restores, 1); assert.equal(result.session_id, 'fresh');
  assert.deepEqual(requests.map(r => r.session_id), ['old', 'fresh']);
  assert.deepEqual(requests[1], { ...requests[0], session_id: 'fresh' });
});

test('second expiry stops without a retry loop', async () => {
  const service = api(); let requests = 0, restores = 0;
  global.fetch = async () => { requests++; return expired; };
  await assert.rejects(service.searchWithRecovery('their links', 'old', {}, async () => { restores++; return 'fresh'; }, () => true), /expired/);
  assert.equal(requests, 2); assert.equal(restores, 1);
});

test('validation errors and explicitly new searches are never automatically retried', async () => {
  const service = api(); let restores = 0;
  global.fetch = async () => ({ ok: false, status: 400, json: async () => ({ detail: 'Foreign selection' }) });
  await assert.rejects(service.searchWithRecovery('compare', 'old', {}, async () => { restores++; return 'fresh'; }, () => true), /Foreign selection/);
  global.fetch = async () => expired;
  await assert.rejects(service.searchWithRecovery('new topic', 'old', { action: 'new_search' }, async () => { restores++; return 'fresh'; }, () => true));
  assert.equal(restores, 0);
});

test('account switch before or during restore cannot send old conversation again', async () => {
  const service = api(); let requests = 0, restores = 0, current = true;
  global.fetch = async () => { requests++; return expired; };
  await assert.rejects(service.searchWithRecovery('their links', 'old', {}, async () => { restores++; return 'fresh'; }, () => false));
  assert.equal(restores, 0);
  await assert.rejects(service.searchWithRecovery('their links', 'old', {}, async () => { restores++; current = false; return 'fresh'; }, () => current));
  assert.equal(restores, 1); assert.equal(requests, 2);
});

test('restore error preserves failure and does not execute the original question again', async () => {
  const service = api(); let requests = 0;
  global.fetch = async () => { requests++; return expired; };
  await assert.rejects(service.searchWithRecovery('their links', 'old', {}, async () => { throw Error('Restore unavailable'); }, () => true), /Restore unavailable/);
  assert.equal(requests, 1);
});
