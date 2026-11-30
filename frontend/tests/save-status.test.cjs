const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/save-status.ts'), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
const exported = { exports: {} };
new Function('exports', source)(exported.exports);
const { saveStatus, MESSAGE_COLUMN_LABELS } = exported.exports;

test('a change that is not saved yet says so', () => {
  assert.deepEqual(saveStatus({ dirty: true, busy: false, justSaved: false }), { tone: 'unsaved', text: 'Unsaved changes' });
});

test('saving wins over everything else', () => {
  assert.equal(saveStatus({ dirty: true, busy: true, justSaved: true }).tone, 'saving');
});

test('after a save the bar confirms it, and a new change replaces the confirmation', () => {
  assert.deepEqual(saveStatus({ dirty: false, busy: false, justSaved: true }), { tone: 'saved', text: 'Saved' });
  assert.equal(saveStatus({ dirty: true, busy: false, justSaved: true }).tone, 'unsaved');
});

test('nothing changed means no status', () => {
  assert.deepEqual(saveStatus({ dirty: false, busy: false, justSaved: false }), { tone: 'idle', text: '' });
});

test('Message center columns say what each switch does', () => {
  assert.equal(MESSAGE_COLUMN_LABELS.in_app, 'Show in My Space');
  assert.equal(MESSAGE_COLUMN_LABELS.email, 'Send by email');
});
