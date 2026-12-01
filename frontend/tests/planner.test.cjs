const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/planner.ts'), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
const exported = { exports: {} };
new Function('exports', source)(exported.exports);
const { emoryDateKey, daysUntil, deadlineLabel, reminderDeadlines, sortTasks, planSummary } = exported.exports;

test('calendar deadlines use Emory dates across midnight and daylight saving', () => {
  assert.equal(emoryDateKey(new Date('2026-10-28T02:00:00Z')), '2026-10-27');
  assert.equal(emoryDateKey(new Date('2026-11-01T06:30:00Z')), '2026-11-01');
  assert.equal(daysUntil('2026-11-02', '2026-10-31'), 2);
  assert.equal(daysUntil('2026-02-30', '2026-02-28'), Infinity);
  assert.equal(deadlineLabel('2026-10-26', '2026-10-27'), '1 day overdue');
  assert.equal(deadlineLabel('2026-10-27', '2026-10-27'), 'Due today');
});

test('overview excludes finished opportunities, completed tasks, and orphan tasks from pending deadlines', () => {
  const items = [{ id: 'a', title: 'Research', status: 'interested', personalDeadline: '2026-10-27' },
    { id: 'b', title: 'Past plan', status: 'completed', personalDeadline: '2026-10-20' }];
  const tasks = [{ id: '1', itemId: 'a', title: 'Overdue', dueDate: '2026-10-26', completed: false },
    { id: '2', itemId: 'a', title: 'Soon', dueDate: '2026-11-02', completed: false },
    { id: '3', itemId: 'a', title: 'Later', dueDate: '2026-11-03', completed: false },
    { id: '4', itemId: 'a', title: 'Done', dueDate: '2026-10-28', completed: true },
    { id: '5', itemId: 'missing', title: 'Orphan', dueDate: '2026-10-28', completed: false }];
  const summary = planSummary(items, tasks, '2026-10-27');
  assert.equal(summary.saved, 2);
  assert.equal(summary.openTasks, 3);
  assert.equal(summary.completedTasks, 1);
  assert.equal(summary.dueSoon, 2);
  assert.equal(summary.overdue, 1);
  assert.deepEqual(summary.deadlines.map(d => d.id), ['1', 'a', '2', '3']);
});

test('task ordering puts overdue first, undated later, and completed last without mutating input', () => {
  const tasks = [{ id: 'done', title: 'Done', dueDate: '2026-10-01', completed: true },
    { id: 'undated', title: 'Undated', completed: false },
    { id: 'soon', title: 'Soon', dueDate: '2026-10-30', completed: false },
    { id: 'late', title: 'Late', dueDate: '2026-10-26', completed: false }];
  assert.deepEqual(sortTasks(tasks).map(t => t.id), ['late', 'soon', 'undated', 'done']);
  assert.equal(tasks[0].id, 'done');
});

test('reminders appear on selected lead times and continue to include overdue deadlines', () => {
  const deadlines = [
    { id: 'overdue', date: '2026-10-26' },
    { id: 'month', date: '2026-11-26' },
    { id: 'two-weeks', date: '2026-11-10' },
    { id: 'unselected', date: '2026-11-06' },
  ];
  assert.deepEqual(reminderDeadlines(deadlines, '2026-10-27', [30, 14, 7, 3, 1]).map(d => d.id),
    ['overdue', 'month', 'two-weeks']);
  assert.deepEqual(reminderDeadlines(deadlines, '2026-10-27', [10]).map(d => d.id), ['overdue', 'unselected']);
});
