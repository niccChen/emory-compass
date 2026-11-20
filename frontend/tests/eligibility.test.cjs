const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/eligibility.ts'), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
const exported = { exports: {} };
new Function('exports', source)(exported.exports);
const { eventEligibility } = exported.exports;
const catalog = JSON.parse(fs.readFileSync(path.join(__dirname, '../../backend/data/seed_catalog.json'), 'utf8'));
const byId = id => catalog.find(record => record.id === id);

test('invite-only class-year events are flagged as limited', () => {
  assert.deepEqual(eventEligibility(byId('career-smbc-resume-review-workshop-2026-11-18')),
    { audience: 'Sophomore undergraduates', limited: true, inviteOnly: true, registrationRequired: false });
});

test('registration required shows even when no audience is listed', () => {
  const lgs = byId('career-lgs-masters-cs-data-science-economics-2026-11-17');
  assert.deepEqual(eventEligibility({ ...lgs, audience: [] }),
    { audience: null, limited: false, inviteOnly: false, registrationRequired: true });
});

test('open audiences are shown but not highlighted', () => {
  const result = eventEligibility(byId('career-grad-school-application-drop-ins-2026-11-20'));
  assert.equal(result.audience, 'All students');
  assert.equal(result.limited, false);
});

test('events with nothing listed and non-events show no line', () => {
  assert.equal(eventEligibility(byId('academic-event-econometrics-soonwoo-kwon-2027-03-31')), null);
  assert.equal(eventEligibility(catalog.find(record => record.record_type === 'faculty')), null);
});
