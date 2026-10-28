const { test, beforeEach } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const { randomUUID } = require('node:crypto');
global.crypto ||= { randomUUID };
let user = null, tables = {}, cache = {}, userMetadata = {};
class Store {
  constructor() { this.rows = new Map(); }
  getItem(k) { return this.rows.get(k) ?? null; }
  setItem(k, v) { this.rows.set(k, String(v)); }
  removeItem(k) { this.rows.delete(k); }
}
const client = {
  auth: { getSession: async () => ({ data: { session: user ? { user: { id: user, user_metadata: userMetadata[user] || {} } } : null } }) },
  from(table) {
    let action = 'select', body, filters = [], options = {}, single = false;
    const query = {
      select() { return query; }, order() { return query; },
      eq(k,v) { filters.push([k,v]); return query; },
      single() { single = true; return query; },
      maybeSingle() { single = true; return query; },
      insert(v) { action = 'insert'; body = v; return query; },
      upsert(v,o={}) { action = 'upsert'; body = v; options = o; return query; },
      update(v) { action = 'update'; body = v; return query; },
      delete() { action = 'delete'; return query; },
      then(resolve,reject) {
        try {
          const rows = tables[table] ||= [];
          const ownerKey = table === 'profiles' ? 'id' : 'user_id';
          const match = r => r[ownerKey] === user && filters.every(([k,v]) => r[k] === v);
          if (action === 'insert' || action === 'upsert') for (const input of Array.isArray(body) ? body : [body]) {
            assert.equal(input[ownerKey], user);
            const keys = (options.onConflict || 'id').split(',');
            const old = rows.find(r => keys.every(k => r[k] === input[k]));
            if (old && !options.ignoreDuplicates) Object.assign(old,input);
            if (!old) rows.push({ id: randomUUID(), notes: '', status: 'interested', ...input });
          }
          if (action === 'update') rows.filter(match).forEach(r => Object.assign(r,body));
          if (action === 'delete') tables[table] = rows.filter(r => !match(r));
          const data = rows.filter(match).map(r => table === 'saved_items' ? { ...r, catalog_records: { title: 'Catalog professor', record_type: 'faculty', source_url: 'https://example.edu/profile' } } : r);
          return Promise.resolve({ data: single ? data[0] : data, error: null }).then(resolve,reject);
        } catch (err) { return Promise.reject(err).then(resolve,reject); }
      },
    };
    return query;
  },
};
function load(name) {
  if (!name.startsWith('@/')) return require(name);
  if (name === '@/lib/supabase') return { supabase: client };
  if (cache[name]) return cache[name].exports;
  let filename = path.join(__dirname,'..',name.replace('@/', '')+'.ts');
  if (!fs.existsSync(filename)) filename += 'x';
  const source = ts.transpileModule(fs.readFileSync(filename,'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX } }).outputText;
  const module = { exports: {} }; cache[name] = module;
  new Function('require','module','exports',source)(load,module,module.exports);
  return module.exports;
}
beforeEach(() => {
  user = null; tables = {}; cache = {}; userMetadata = {};
  global.localStorage = new Store(); global.sessionStorage = new Store();
  global.window = { localStorage: global.localStorage };
});
const input = { title: 'QA internship', organization: 'QA organization', url: 'https://example.edu/opportunity', deadline: '2026-11-10', notes: 'Prepare resume' };

test('guest external opportunities and tasks survive reload, edits and removal',async () => {
  let saved = load('@/lib/saved'), tasks = load('@/lib/tasks');
  await saved.addExternalOpportunity(input);
  const item = (await saved.loadSavedItems())[0];
  await tasks.addTask(item,'Prepare resume','2026-11-05');
  const task = (await tasks.loadTasks())[0];
  await tasks.updateTask(task.id,{ completed:true, dueDate:'2026-11-06' });
  await saved.updateSavedItem(item.id,{ status:'applied', notes:'Applied', personalDeadline:'' },item.itemType);
  cache = {}; saved = load('@/lib/saved'); tasks = load('@/lib/tasks');
  assert.equal((await saved.loadSavedItems())[0].status,'applied');
  assert.equal((await tasks.loadTasks())[0].completed,true);
  assert.equal((await tasks.loadTasks())[0].dueDate,'2026-11-06');
  await saved.removeSavedItem(item.id,item.itemType);
  assert.deepEqual(await saved.loadSavedItems(),[]);
  assert.deepEqual(await tasks.loadTasks(),[]);
});

test('reject unsafe URLs and blank tasks without writing data',async () => {
  const saved = load('@/lib/saved'), tasks = load('@/lib/tasks');
  for (const url of ['javascript:alert(1)','https://user:secret@example.edu/']) await assert.rejects(saved.addExternalOpportunity({ ...input,url }));
  await assert.rejects(tasks.addTask({ id:'x' },'   ',''));
  assert.deepEqual(await saved.loadSavedItems(),[]);
});

test('sign-in imports catalog items, external opportunities and tasks with correct parent IDs',async () => {
  const saved = load('@/lib/saved'), tasks = load('@/lib/tasks');
  await saved.saveRecord({ id:'faculty-qa',record_type:'faculty',title:'QA professor',source_url:'https://example.edu/profile' });
  await saved.addExternalOpportunity(input);
  const local = await saved.loadSavedItems();
  for (const item of local) await tasks.addTask(item,'QA task','2026-11-01');
  user = 'user-a';
  assert.equal(await saved.importLocalItems(),2);
  const cloud = await saved.loadSavedItems();
  assert.equal(cloud.length,2);
  for (const task of await tasks.loadTasks()) assert.ok(cloud.some(item => item.id === task.itemId));
  assert.equal(await saved.importLocalItems(),0);
  const external = cloud.find(i => i.itemType === 'external_internship');
  await saved.updateSavedItem(external.id,{ status:'applied',personalDeadline:'2026-11-12' },external.itemType);
  assert.equal(tables.external_opportunities[0].deadline,'2026-11-12');
  assert.equal(tables.external_opportunities[0].status,'applied');
  user = 'user-b';
  assert.deepEqual(await saved.loadSavedItems(),[]);
  assert.deepEqual(await tasks.loadTasks(),[]);
});

test('conversation snapshots persist and archive reversibly; account history is separate',async () => {
  const history = load('@/lib/conversation-history');
  const snapshot = { sessionId:'old-server-session',turns:[],draft:'QA research',selectedIds:[],results:[] };
  const guestId = randomUUID();
  await history.writeHistory(null,guestId,snapshot);
  assert.deepEqual(await history.readHistory(null,guestId),snapshot);
  await history.archiveHistory(null,guestId,true);
  assert.equal((await history.listHistory(null))[0].archived,true);
  await history.archiveHistory(null,guestId,false);
  assert.equal((await history.listHistory(null))[0].archived,false);
  user = 'user-a'; const id = randomUUID();
  await history.writeHistory(user,id,snapshot);
  assert.equal((await history.listHistory(user)).length,1);
  user = 'user-b';
  assert.deepEqual(await history.listHistory(user),[]);
  assert.equal((await history.listHistory(null))[0].id,guestId);
});

test('homepage handoff is one-time and belongs to the same account', () => {
  const conversations = load('@/lib/compass-conversation');
  const snapshot = { sessionId:'qa',turns:[],draft:'QA handoff',selectedIds:[],results:[] };
  conversations.saveConversationHandoff('user-a',snapshot);
  assert.equal(conversations.loadConversationHandoff('user-b'),null);
  assert.equal(conversations.loadConversationHandoff(null),null);
  assert.deepEqual(conversations.loadConversationHandoff('user-a'),snapshot);
  assert.equal(conversations.loadConversationHandoff('user-a'),null);
});

test('profiles persist separately for guests and each signed-in student', async () => {
  let profiles = load('@/lib/profile');
  const guest = { ...profiles.emptyProfile, display_name: ' Guest ', major: 'Computer Science',
    graduation_year: 2028, research_interests: ['NLP', 'NLP', ' '], career_interests: ['Research'] };
  await profiles.saveStudentProfile(guest, null);
  cache = {}; profiles = load('@/lib/profile');
  assert.equal((await profiles.loadStudentProfile(null)).display_name, 'Guest');
  assert.deepEqual((await profiles.loadStudentProfile(null)).research_interests, ['NLP']);
  user = 'user-a';
  assert.deepEqual(await profiles.loadStudentProfile(user), profiles.emptyProfile);
  await profiles.saveStudentProfile({ ...guest, display_name: 'Student A' }, user);
  assert.equal((await profiles.loadStudentProfile(user)).display_name, 'Student A');
  user = 'user-b';
  assert.deepEqual(await profiles.loadStudentProfile(user), profiles.emptyProfile);
  await assert.rejects(profiles.saveStudentProfile(guest, 'user-a'), /account changed/);
  await assert.rejects(profiles.loadStudentProfile(null), /account changed/);
  await profiles.saveStudentProfile({ ...profiles.emptyProfile, display_name: 'Student B' }, user);
  user = 'user-a';
  assert.equal((await profiles.loadStudentProfile(user)).display_name, 'Student A');
  user = null;
  assert.equal((await profiles.loadStudentProfile(null)).display_name, 'Guest');
});

test('invalid profile edits never overwrite a saved profile', async () => {
  const profiles = load('@/lib/profile');
  await profiles.saveStudentProfile({ ...profiles.emptyProfile, display_name: 'Keep me' }, null);
  for (const patch of [{ graduation_year: 1999 }, { graduation_year: 2028.5 },
    { display_name: 'x'.repeat(81) }, { research_interests: Array(13).fill('a') }]) {
    await assert.rejects(profiles.saveStudentProfile({ ...profiles.emptyProfile, ...patch }, null));
  }
  assert.equal((await profiles.loadStudentProfile(null)).display_name, 'Keep me');
});

test('registration requires a name, major, and graduation year; undecided students are supported', () => {
  const profiles = load('@/lib/profile');
  const basics = { ...profiles.emptyProfile, display_name: ' Student ', major: ' Undecided ', graduation_year: 2029 };
  assert.equal(profiles.hasBasicProfile(profiles.emptyProfile), false);
  assert.equal(profiles.requireBasicProfile(basics).display_name, 'Student');
  assert.equal(profiles.requireBasicProfile(basics).major, 'Undecided');
  assert.equal(profiles.hasBasicProfile(profiles.requireBasicProfile(basics)), true);
  for (const patch of [{ display_name: ' ' }, { major: '' }, { graduation_year: null }, { graduation_year: 2029.5 }]) {
    assert.throws(() => profiles.requireBasicProfile({ ...basics, ...patch }));
  }
});

test('signup details reach the profile after confirmation and never overwrite later edits', async () => {
  const profiles = load('@/lib/profile');
  user = 'new-student';
  userMetadata[user] = { compass_profile: { display_name: 'Registered Student', major: 'Biology', graduation_year: 2029 } };
  tables.profiles = [{ id: user, display_name: null, major: null, graduation_year: null, research_interests: [], career_interests: [] }];
  const restored = await profiles.loadStudentProfile(user);
  assert.equal(restored.display_name, 'Registered Student');
  assert.equal(restored.major, 'Biology');
  assert.equal(tables.profiles[0].graduation_year, 2029);
  await profiles.saveStudentProfile({ ...restored, display_name: 'Preferred Name', major: 'Computer Science' }, user);
  assert.equal((await profiles.loadStudentProfile(user)).display_name, 'Preferred Name');
  assert.equal((await profiles.loadStudentProfile(user)).major, 'Computer Science');
  user = 'other-student';
  assert.deepEqual(await profiles.loadStudentProfile(user), profiles.emptyProfile);
});

test('signup restoration fills only missing basics and ignores malformed metadata', () => {
  const profiles = load('@/lib/profile');
  const partial = { ...profiles.emptyProfile, display_name: 'My chosen name', research_interests: ['NLP'] };
  const merged = profiles.mergeRegistrationProfile(partial, { compass_profile: { display_name: 'Old Name', major: 'Undecided', graduation_year: 2028 } });
  assert.equal(merged.display_name, 'My chosen name');
  assert.equal(merged.major, 'Undecided');
  assert.deepEqual(merged.research_interests, ['NLP']);
  assert.deepEqual(profiles.mergeRegistrationProfile(partial, { compass_profile: { display_name: ['wrong type'], graduation_year: -1 } }), partial);
});

test('answer renderer links only known source and destination URLs', () => {
  const React = require('react');
  const { renderToStaticMarkup } = require('react-dom/server');
  const { CompassAnswer } = load('@/components/CompassAnswer');
  const html = renderToStaticMarkup(React.createElement(CompassAnswer,{response:{
    answer:'Lab: https://example.edu/lab/ . Unknown: https://untrusted.example/ . [bad](javascript:alert(1)) [faculty-qa catalog_profile](https://example.edu/profile/)',
    evidence:[{record_id:'faculty-qa',source:'catalog_profile',title:'QA professor',source_url:'https://example.edu/profile/',link_url:'https://example.edu/lab/'}],
  }}));
  assert.ok(html.includes('href="https://example.edu/lab/"'));
  assert.ok(!html.includes('href="https://untrusted.example/"'));
  assert.ok(!html.includes('href="javascript:'));
  assert.ok(html.includes('>QA professor</a>'));
  assert.ok(!html.includes('>faculty-qa catalog_profile</a>'));
});
