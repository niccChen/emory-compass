const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/past-events.ts'), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
const exported = { exports: {} };
new Function('exports', source)(exported.exports);
const { pastEvents, endedLabel } = exported.exports;

const NOW = new Date('2026-11-28T12:00:00-05:00');
const record = (id, start, end, extra = {}) => ({ id, record_type: 'career_event', event_start: start, event_end: end, ...extra });
const saved = (id, itemId, itemType = 'career_event', eventSnapshot = null) => ({ id, itemId, itemType, eventSnapshot });

test('saved events that ended are past; upcoming and running ones are not', () => {
  const catalog = [
    record('smbc', '2026-11-18T12:00:00-05:00', '2026-11-18T13:00:00-05:00'),
    record('uta', '2027-01-29T09:00:00-05:00', '2027-01-29T14:00:00-05:00'),
    record('today', '2026-11-28T11:00:00-05:00', '2026-11-28T13:00:00-05:00'),
  ];
  const past = pastEvents([saved('a', 'smbc'), saved('b', 'uta'), saved('c', 'today')], catalog, NOW);
  assert.deepEqual([...past.keys()], ['a']);
  assert.equal(past.get('a'), '2026-11-18T13:00:00-05:00');
});

test('an event with only a start time is past once it starts', () => {
  const past = pastEvents([saved('a', 'talk')], [record('talk', '2026-11-20T16:00:00-05:00', null)], NOW);
  assert.equal(past.get('a'), '2026-11-20T16:00:00-05:00');
});

test('the current catalog time wins over the time saved with the item', () => {
  const moved = record('moved', '2026-12-05T10:00:00-05:00', '2026-12-05T11:00:00-05:00');
  const item = saved('a', 'moved', 'career_event', { event_start: '2026-11-20T10:00:00-05:00', event_end: '2026-11-20T11:00:00-05:00' });
  assert.equal(pastEvents([item], [moved], NOW).size, 0);
});

test('an event no longer in the catalog uses its saved time', () => {
  const item = saved('a', 'gone', 'academic_event', { event_start: '2026-11-10T10:00:00-05:00', event_end: '2026-11-10T11:00:00-05:00' });
  assert.equal(pastEvents([item], [], NOW).get('a'), '2026-11-10T11:00:00-05:00');
});

test('faculty, resources, external items and events without times are never past', () => {
  const items = [saved('a', 'prof', 'faculty'), saved('b', 'link', 'external_internship'), saved('c', 'tbd')];
  assert.equal(pastEvents(items, [record('tbd', null, null)], NOW).size, 0);
});

test('a missing catalog still works', () => {
  assert.equal(pastEvents([saved('a', 'x')], null, NOW).size, 0);
});

test('ended labels use Emory time and add the year only when it differs', () => {
  assert.equal(endedLabel('2026-11-18T13:00:00-05:00', NOW), 'Ended Nov 18');
  assert.equal(endedLabel('2026-11-19T03:30:00Z', NOW), 'Ended Nov 18');
  assert.equal(endedLabel('2025-12-02T13:00:00-05:00', NOW), 'Ended Dec 2, 2025');
});
