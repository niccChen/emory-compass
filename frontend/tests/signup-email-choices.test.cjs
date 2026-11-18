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
const registration = (extra = {}) => ({ compass_profile: { display_name: 'Pat Lee', major: 'Biology', graduation_year: 2028, ...extra } });
const enabled = (profile) => profiles.SIGNUP_EMAIL_CATEGORIES.map(c => c.id).filter(id => profiles.notificationEnabled(profile, id, 'email'));

test('sign-up offers every email-capable category, in message center order', () => {
  assert.deepEqual(profiles.SIGNUP_EMAIL_CATEGORIES.map(c => c.id),
    ['deadline_reminders', 'overdue_alerts', 'daily_summary', 'new_matches', 'event_changes']);
});

test('no choice at sign-up means no email at all', () => {
  for (const extra of [{}, { email_categories: [] }]) {
    const restored = profiles.mergeRegistrationProfile(profiles.emptyProfile, registration(extra));
    assert.equal(restored.display_name, 'Pat Lee');
    assert.deepEqual(restored.notification_channels, ['in_app']);
    assert.deepEqual(enabled(restored), []);
  }
});

test('chosen kinds and only those are emailed', () => {
  const restored = profiles.mergeRegistrationProfile(profiles.emptyProfile,
    registration({ email_categories: ['daily_summary', 'deadline_reminders'] }));
  assert.deepEqual(restored.notification_channels, ['in_app', 'email']);
  assert.deepEqual(enabled(restored), ['deadline_reminders', 'daily_summary']);
  // Defaults that would otherwise email (overdue, event changes) stay off; in-site settings are untouched.
  assert.equal(restored.notification_categories.overdue_alerts.email, false);
  assert.equal(restored.notification_categories.event_changes.email, false);
  assert.equal(restored.notification_categories.overdue_alerts.in_app, true);
  // The saved settings pass the same validation the database applies.
  assert.deepEqual(profiles.normalizeCategories(restored.notification_categories), restored.notification_categories);
});

test('malformed or unknown choices are ignored, not partly applied', () => {
  for (const bad of [['sms_blast'], ['deadline_reminders', 'sms_blast'], 'deadline_reminders', [1], { 0: 'daily_summary' },
    ['deadline_reminders', 'overdue_alerts', 'daily_summary', 'new_matches', 'event_changes', 'event_changes']]) {
    const restored = profiles.mergeRegistrationProfile(profiles.emptyProfile, registration({ email_categories: bad }));
    assert.deepEqual(restored.notification_channels, ['in_app'], JSON.stringify(bad));
  }
});

test('sign-up choices never override a profile that already exists', () => {
  const existing = { ...profiles.emptyProfile, display_name: 'Pat', major: 'Biology', graduation_year: 2028 };
  const restored = profiles.mergeRegistrationProfile(existing, registration({ email_categories: ['daily_summary'] }));
  assert.equal(restored, existing);
});

test('the sign-up form sends the choices with the registration details', () => {
  const page = fs.readFileSync(path.join(__dirname, '..', 'app/login/page.tsx'), 'utf8');
  assert.match(page, /email_categories: emailChoices/);
  assert.match(page, /useState<NotificationCategory\[\]>\(\[\]\)/); // everything starts unchecked
});
