// THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
// A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
// - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/submit-on-enter.ts'), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
const exported = { exports: {} };
new Function('exports', source)(exported.exports);
const { submitOnEnter } = exported.exports;

function press(key, { shiftKey = false, isComposing = false, form = true } = {}) {
  const calls = { submitted: 0, prevented: 0 };
  submitOnEnter({
    key, shiftKey, nativeEvent: { isComposing },
    currentTarget: { form: form ? { requestSubmit: () => { calls.submitted += 1; } } : null },
    preventDefault: () => { calls.prevented += 1; },
  });
  return calls;
}

test('Enter sends the question', () => {
  assert.deepEqual(press('Enter'), { submitted: 1, prevented: 1 });
});

test('Shift+Enter keeps a new line', () => {
  assert.deepEqual(press('Enter', { shiftKey: true }), { submitted: 0, prevented: 0 });
});

test('Enter that confirms an input-method candidate does not send', () => {
  assert.deepEqual(press('Enter', { isComposing: true }), { submitted: 0, prevented: 0 });
});

test('other keys and boxes outside a form are left alone', () => {
  assert.deepEqual(press('a'), { submitted: 0, prevented: 0 });
  assert.deepEqual(press('Enter', { form: false }), { submitted: 0, prevented: 0 });
});
