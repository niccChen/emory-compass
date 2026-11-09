const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

class Store { constructor() { this.rows = new Map(); } getItem(k) { return this.rows.get(k) ?? null; } setItem(k, v) { this.rows.set(k, String(v)); } removeItem(k) { this.rows.delete(k); } }
global.localStorage = new Store();
const cache = {};
function load(name) {
  if (!name.startsWith('@/')) return require(name);
  if (name === '@/lib/supabase') return { supabase: null };
  if (name === '@/lib/saved') return { currentUserId: async () => null };
  if (cache[name]) return cache[name].exports;
  const filename = path.join(__dirname, '..', name.replace('@/', '') + '.ts');
  const source = ts.transpileModule(fs.readFileSync(filename, 'utf8'),
    { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
  const module = { exports: {} };
  cache[name] = module;
  new Function('exports', 'require', 'module', source)(module.exports, load, module);
  return module.exports;
}
const profiles = load('@/lib/profile');
const { newMatches, eventChanges, profileTerms } = load('@/lib/notifications');

const profile = (changes = {}) => ({ ...profiles.emptyProfile, notification_channels: ['in_app', 'email'], ...changes });

test('message center defaults mirror the database defaults', () => {
  const settings = profiles.normalizeCategories(undefined);
  assert.deepEqual(settings, {
    deadline_reminders: { in_app: true, email: true }, overdue_alerts: { in_app: true, email: true },
    daily_summary: { email: false }, new_matches: { in_app: true, email: false }, event_changes: { in_app: true, email: true },
  });
  assert.deepEqual(profiles.normalizeCategories({ overdue_alerts: { email: false } }).overdue_alerts, { in_app: true, email: false });
});

test('invalid message settings are rejected before they reach the database', () => {
  for (const bad of [[], 'on', { sms: { email: true } }, { overdue_alerts: { email: 'yes' } }, { daily_summary: { in_app: true } }, { overdue_alerts: { push: true } }]) {
    assert.throws(() => profiles.normalizeCategories(bad), /valid message settings/);
  }
});

test('a category reaches a channel only when that channel is selected', () => {
  const both = profile();
  assert.equal(profiles.notificationEnabled(both, 'overdue_alerts', 'email'), true);
  assert.equal(profiles.notificationEnabled(both, 'daily_summary', 'email'), false);
  assert.equal(profiles.notificationEnabled(both, 'daily_summary', 'in_app'), false);
  const inSiteOnly = profile({ notification_channels: ['in_app'] });
  assert.equal(profiles.notificationEnabled(inSiteOnly, 'overdue_alerts', 'email'), false);
  assert.equal(profiles.notificationEnabled(profile({ notification_channels: [] }), 'deadline_reminders', 'in_app'), false);
  const muted = profile({ notification_categories: { ...both.notification_categories, overdue_alerts: { in_app: false, email: true } } });
  assert.equal(profiles.notificationEnabled(muted, 'overdue_alerts', 'in_app'), false);
  assert.equal(profiles.notificationEnabled(muted, 'overdue_alerts', 'email'), true);
});

test('guest message settings survive a reload', async () => {
  const next = profile({ notification_channels: ['in_app'],
    notification_categories: { ...profiles.emptyProfile.notification_categories, new_matches: { in_app: false, email: false } } });
  await profiles.saveStudentProfile(next, null);
  const loaded = await profiles.loadStudentProfile(null);
  assert.deepEqual(loaded.notification_categories.new_matches, { in_app: false, email: false });
  assert.deepEqual(loaded.notification_categories.event_changes, { in_app: true, email: true });
});

const record = (id, changes = {}) => ({ id, record_type: 'academic_event', title: id, organization: 'Emory', department: null,
  summary: '', tags: [], audience: [], event_start: '2026-11-25T16:00:00-05:00', event_end: '2026-11-25T17:00:00-05:00',
  location: 'Atwood 240', source_name: 'Test', source_url: 'https://example.edu/' + id, source_excerpt: '', contact_url: null,
  registration_url: null, last_verified_at: '2026-11-09', lifecycle_status: 'active', added_on: '2026-11-09', ...changes });

test('New for you lists recent records that match the major or interests', () => {
  const student = profile({ major: 'Computer Science', research_interests: ['natural language processing', 'ai'] });
  assert.deepEqual(profileTerms(student), ['natural language processing', 'computer science']);
  const catalog = [
    record('nlp-talk', { tags: ['natural language processing'] }),
    record('cs-dept', { department: 'Computer Science', added_on: '2026-10-30' }),
    record('too-old', { department: 'Computer Science', added_on: '2026-10-20' }),
    record('original', { department: 'Computer Science', added_on: null }),
    record('ended', { department: 'Computer Science', lifecycle_status: 'expired' }),
    record('saved', { department: 'Computer Science' }),
    record('chemistry', { department: 'Chemistry' }),
  ];
  const items = [{ id: 's1', itemId: 'saved', itemType: 'academic_event', title: 'saved', sourceUrl: '', status: 'interested' }];
  const found = newMatches(catalog, student, items, '2026-11-11');
  assert.deepEqual(found.map(match => match.record.id), ['nlp-talk', 'cs-dept']);
  assert.equal(found[0].term, 'natural language processing');
  assert.deepEqual(newMatches(catalog, profile({ major: 'Undecided' }), [], '2026-11-11'), []);
});

test('Event updates flag moved, relocated and removed events only', () => {
  const snapshot = { event_start: '2026-11-25T21:00:00+00:00', event_end: '2026-11-25T22:00:00+00:00', location: 'Atwood 240' };
  const item = (id, changes = {}) => ({ id: 'saved-' + id, itemId: id, itemType: 'academic_event', title: id, sourceUrl: '', status: 'interested', eventSnapshot: snapshot, ...changes });
  const catalog = [
    record('same'),
    record('moved', { event_start: '2026-11-26T16:00:00-05:00', event_end: '2026-11-26T17:00:00-05:00' }),
    record('new-room', { location: 'Atwood 360' }),
    record('ended', { location: 'Elsewhere', lifecycle_status: 'expired' }),
    record('done', { location: 'Elsewhere' }),
  ];
  const items = [item('same'), item('moved'), item('new-room'), item('ended'), item('gone'),
    item('done', { status: 'attended' }), item('untracked', { eventSnapshot: null })];
  const changes = eventChanges(items, catalog);
  assert.deepEqual(changes.map(change => [change.item.itemId, change.changes]),
    [['moved', ['time']], ['new-room', ['location']], ['gone', ['removed']]]);
});
