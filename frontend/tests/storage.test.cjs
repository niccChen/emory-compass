const { test, beforeEach } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const { randomUUID } = require('node:crypto');
global.crypto ||= { randomUUID };
let user = null, tables = {}, cache = {}, userMetadata = {}, dbInterceptor = null, revisionCounter = 0;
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
          const injected = dbInterceptor?.({ table, action, body, filters, options });
          if (injected) return Promise.resolve(injected).then(resolve, reject);
          const rows = tables[table] ||= [];
          let writtenRows = null;
          const ownerKey = table === 'profiles' ? 'id' : 'user_id';
          const match = r => r[ownerKey] === user && filters.every(([k,v]) => r[k] === v);
          if (action === 'insert' || action === 'upsert') for (const input of Array.isArray(body) ? body : [body]) {
            assert.equal(input[ownerKey], user);
            const keys = (options.onConflict || 'id').split(',');
            const old = rows.find(r => keys.every(k => r[k] === input[k]));
            if (action === 'insert' && old) return Promise.resolve({data:null,error:{code:'23505',message:'duplicate'}}).then(resolve,reject);
            if (old && !options.ignoreDuplicates) Object.assign(old,input);
            if (!old) rows.push({ id: randomUUID(), notes: '', status: 'interested', updated_at: String(++revisionCounter), ...input });
            writtenRows = rows.filter(r => keys.every(k => r[k] === input[k]));
          }
          if (action === 'update') { writtenRows = rows.filter(match); writtenRows.forEach(r => Object.assign(r,body,{updated_at:String(++revisionCounter)})); }
          if (action === 'delete') tables[table] = rows.filter(r => !match(r));
          const data = (writtenRows || rows.filter(match)).map(r => table === 'saved_items' ? { ...r, catalog_records: { title: 'Catalog professor', record_type: 'faculty', source_url: 'https://example.edu/profile' } } : r);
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
  user = null; tables = {}; cache = {}; userMetadata = {}; dbInterceptor = null;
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
    graduation_year: 2028, research_interests: ['NLP', 'NLP', ' '], career_interests: ['Research'],
    notification_channels: ['in_app', 'email'], reminder_days_before: [1, 30, 7, 7, 10] };
  await profiles.saveStudentProfile(guest, null);
  cache = {}; profiles = load('@/lib/profile');
  assert.equal((await profiles.loadStudentProfile(null)).display_name, 'Guest');
  assert.deepEqual((await profiles.loadStudentProfile(null)).research_interests, ['NLP']);
  assert.deepEqual((await profiles.loadStudentProfile(null)).notification_channels, ['in_app', 'email']);
  assert.deepEqual((await profiles.loadStudentProfile(null)).reminder_days_before, [30, 10, 7, 1]);
  await profiles.saveStudentProfile({ ...guest, notification_channels: [] }, null);
  assert.deepEqual((await profiles.loadStudentProfile(null)).notification_channels, []);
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
    { display_name: 'x'.repeat(81) }, { research_interests: Array(13).fill('a') },
    { notification_channels: ['sms'] }, { reminder_days_before: [0] }, { reminder_days_before: [366] },
    { reminder_days_before: Array.from({ length: 11 }, (_, index) => index + 1) },
    { notification_channels: ['in_app'], reminder_days_before: [] }]) {
    await assert.rejects(profiles.saveStudentProfile({ ...profiles.emptyProfile, ...patch }, null));
  }
  assert.equal((await profiles.loadStudentProfile(null)).display_name, 'Keep me');
});

test('dismissed reminders are private, persist, and only hide the current reminder date', async () => {
  const reminders = load('@/lib/reminders');
  const deadline = { id: randomUUID(), kind: 'task', title: 'Submit application', context: 'Internship', date: '2026-12-01' };
  await reminders.markRemindersRead([deadline], '2026-11-01', null);
  assert.ok((await reminders.loadReadReminderKeys(null, '2026-11-01')).has(reminders.reminderOccurrenceKey(deadline, '2026-11-01')));
  assert.equal((await reminders.loadReadReminderKeys(null, '2026-11-02')).size, 0);
  user = 'user-a';
  await reminders.markRemindersRead([deadline], '2026-11-03', user);
  assert.ok((await reminders.loadReadReminderKeys(user, '2026-11-03')).has(reminders.reminderOccurrenceKey(deadline, '2026-11-03')));
  user = 'user-b';
  assert.equal((await reminders.loadReadReminderKeys(user, '2026-11-03')).size, 0);
  await assert.rejects(reminders.markRemindersRead([deadline], '2026-11-03', 'user-a'), /account changed/);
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


test('saved card IDs reload from guest storage and remain scoped to the signed-in owner', async () => {
  const saved = load('@/lib/saved');
  const record = { id:'faculty-qa',record_type:'faculty',title:'QA professor',source_url:'https://example.edu/profile' };
  await saved.saveRecord(record, null);
  assert.deepEqual([...await saved.loadSavedRecordIds(null)], ['faculty-qa']);
  cache = {}; assert.deepEqual([...await load('@/lib/saved').loadSavedRecordIds(null)], ['faculty-qa']);
  user = 'student-a';
  assert.deepEqual([...await saved.loadSavedRecordIds(user)], []);
  await saved.saveRecord(record, user);
  assert.deepEqual([...await saved.loadSavedRecordIds(user)], ['faculty-qa']);
  user = 'student-b';
  assert.deepEqual([...await saved.loadSavedRecordIds(user)], []);
  await assert.rejects(saved.saveRecord(record, 'student-a'), /account changed/);
  assert.equal((tables.saved_items || []).filter(r => r.user_id === 'student-b').length, 0);
  user = null;
  const local = (await saved.loadSavedItems())[0];
  await saved.removeSavedItem(local.id, local.itemType);
  assert.deepEqual([...await saved.loadSavedRecordIds(null)], []);
});

test('successful saves and removals notify mounted cards; duplicate save does not create another row', async () => {
  const events = [];
  window.dispatchEvent = event => { events.push(event.type); return true; };
  const saved = load('@/lib/saved');
  const record = { id:'faculty-qa',record_type:'faculty',title:'QA professor',source_url:'https://example.edu/profile' };
  await saved.saveRecord(record, null);
  assert.equal(events.at(-1), saved.SAVED_ITEMS_CHANGED);
  await saved.saveRecord(record, null);
  assert.equal((await saved.loadSavedItems()).length, 1);
  const local = (await saved.loadSavedItems())[0];
  await saved.removeSavedItem(local.id, local.itemType);
  assert.equal(events.at(-1), saved.SAVED_ITEMS_CHANGED);
  user = 'student-a';
  await saved.saveRecord(record, user);
  const cloud = (await saved.loadSavedItems())[0];
  await saved.removeSavedItem(cloud.id, cloud.itemType);
  assert.equal(events.at(-1), saved.SAVED_ITEMS_CHANGED);
  assert.deepEqual([...await saved.loadSavedRecordIds(user)], []);
});


function guestSnapshot(query = 'QA browser migration') {
  return { sessionId: 'qa-session', turns: [{ query, response: { session_id: 'qa-session', answer: 'QA answer', plan: { intent:'new_search' },
    results: [], verification: {status:'supported'}, evidence:[], alignment:[], trace:[], warnings:[] } }],
    draft: 'QA unsent draft', selectedIds: [], results: [] };
}

test('guest chats import with archive, draft, selected context and active continuation exactly once', async () => {
  const history = load('@/lib/conversation-history');
  const archived = randomUUID(), active = randomUUID();
  history.writeGuestHistory(archived, guestSnapshot('Archived QA'));
  await history.archiveHistory(null, archived, true);
  const snapshot = guestSnapshot('Active QA');
  history.writeGuestHistory(active, snapshot);
  user = 'user-a';
  const result = await history.importGuestHistory(user);
  assert.equal(result.count, 2); assert.ok(result.activeId);
  assert.equal(tables.conversations.find(row => row.id === result.activeId).archived, false);
  assert.equal(tables.conversations.filter(row => row.archived).length, 1);
  assert.deepEqual(await history.readHistory(user, result.activeId), snapshot);
  assert.equal(localStorage.getItem('compass.ask.active.user-a'), result.activeId);
  assert.equal(history.takeImportedConversation(user), result.activeId);
  assert.equal(history.takeImportedConversation(user), null);
  assert.deepEqual(await history.listHistory(null), []);
  assert.equal((await history.importGuestHistory(user)).count, 0);
  assert.equal(tables.conversations.length, 2);
});

test('failed import retains original snapshot and stable owner claim; B cannot adopt it', async () => {
  const history = load('@/lib/conversation-history'), id = randomUUID(), snapshot = guestSnapshot();
  history.writeGuestHistory(id, snapshot); user = 'user-a';
  dbInterceptor = ({table, action}) => table === 'conversations' && action === 'upsert' ? {data:null,error:{message:'Injected outage'}} : null;
  await assert.rejects(history.importGuestHistory(user), /kept for this account/);
  const pending = JSON.parse(localStorage.getItem('compass.ask.history.v1'))[0];
  assert.equal(pending.importOwner, 'user-a'); assert.ok(pending.importId);
  assert.deepEqual(pending.snapshot, snapshot);
  user = 'user-b'; dbInterceptor = null;
  assert.equal((await history.importGuestHistory(user)).count, 0);
  assert.deepEqual(await history.listHistory(user), []);
  assert.deepEqual(await history.listHistory(null), []);
  user = 'user-a';
  const result = await history.importGuestHistory(user, true);
  assert.equal(result.activeId, pending.importId);
  assert.deepEqual(await history.readHistory(user, result.activeId), snapshot);
});

test('lost acknowledgement retries without replacing an existing cloud edit or duplicating history', async () => {
  const history = load('@/lib/conversation-history'), id = randomUUID();
  history.writeGuestHistory(id, guestSnapshot()); user = 'user-a';
  dbInterceptor = ({table, action}) => table === 'conversations' && action === 'select' ? {data:null,error:{message:'Ack lost'}} : null;
  await assert.rejects(history.importGuestHistory(user), /browser copy has been kept/);
  assert.equal(tables.conversations.length, 1);
  tables.conversations[0].title = 'Cloud title edited by owner';
  tables.conversations[0].archived = true;
  dbInterceptor = null;
  await history.importGuestHistory(user);
  assert.equal(tables.conversations.length, 1);
  assert.equal(tables.conversations[0].title, 'Cloud title edited by owner');
  assert.equal(tables.conversations[0].archived, true);
});

test('owner switch during remote write leaves pending data bound to A and no B copy', async () => {
  const history = load('@/lib/conversation-history'), id = randomUUID();
  history.writeGuestHistory(id, guestSnapshot()); user = 'user-a';
  dbInterceptor = ({table, action}) => { if (table === 'conversations' && action === 'select') { user = 'user-b'; dbInterceptor = null; } return null; };
  await assert.rejects(history.importGuestHistory('user-a'));
  assert.equal(JSON.parse(localStorage.getItem('compass.ask.history.v1'))[0].importOwner, 'user-a');
  assert.equal((await history.importGuestHistory('user-b')).count, 0);
  assert.equal((tables.conversations || []).filter(row => row.user_id === 'user-b').length, 0);
  user = 'user-a'; await history.importGuestHistory(user);
  assert.equal(tables.conversations.length, 1);
});

test('concurrent imports do not duplicate rows and do not erase new unrelated guest work', async () => {
  const history = load('@/lib/conversation-history'), id = randomUUID(), later = randomUUID();
  history.writeGuestHistory(id, guestSnapshot()); user = 'user-a';
  dbInterceptor = ({table, action}) => {
    if (table === 'conversations' && action === 'upsert') { dbInterceptor = null; history.writeGuestHistory(later, guestSnapshot('Later guest work')); }
    return null;
  };
  await history.importGuestHistory(user);
  assert.equal((await history.listHistory(null))[0].id, later);
  const results = await Promise.all([history.importGuestHistory(user), history.importGuestHistory(user)]);
  assert.equal(results.reduce((n,r)=>n+r.count,0), 1);
  assert.equal(tables.conversations.length, 2);
});

test('initial authenticated load imports only previously claimed work, not unrelated guest history', async () => {
  const history = load('@/lib/conversation-history'), id = randomUUID();
  history.writeGuestHistory(id, guestSnapshot()); user = 'user-a';
  assert.equal((await history.importGuestHistory(user, true)).count, 0);
  assert.equal((await history.listHistory(null)).length, 1);
  assert.equal((tables.conversations || []).length, 0);
});

test('browser storage failure preserves existing row and prevents any remote write until claim is durable', async () => {
  const history = load('@/lib/conversation-history'), id = randomUUID();
  history.writeGuestHistory(id, guestSnapshot());
  const original = localStorage.getItem('compass.ask.history.v1');
  const store = localStorage.setItem.bind(localStorage);
  localStorage.setItem = () => { throw Error('Quota unavailable'); };
  user = 'user-a'; await assert.rejects(history.importGuestHistory(user));
  assert.equal(localStorage.getItem('compass.ask.history.v1'), original);
  assert.equal((tables.conversations || []).length, 0);
  localStorage.setItem = store; await history.importGuestHistory(user);
  assert.equal(tables.conversations.length, 1);
});

test('homepage handoff keeps guest conversation identity instead of creating another import', async () => {
  const history = load('@/lib/conversation-history'), conversations = load('@/lib/compass-conversation');
  const id = randomUUID(), snapshot = guestSnapshot();
  history.writeGuestHistory(id, snapshot);
  conversations.saveConversationHandoff(null, snapshot, id);
  const handoff = conversations.loadConversationHandoffEntry(null);
  assert.equal(handoff.historyId, id);
  history.writeGuestHistory(handoff.historyId, handoff.snapshot);
  assert.equal((await history.listHistory(null)).length, 1);
});

test('legacy guest cache cannot resurrect already moved conversations after sign-out', async () => {
  const history = load('@/lib/conversation-history'), conversations = load('@/lib/compass-conversation');
  const id = randomUUID(), snapshot = guestSnapshot();
  history.writeGuestHistory(id, snapshot); conversations.saveConversation(snapshot);
  assert.equal(history.canRestoreGuestLegacy(), true);
  user = 'user-a'; await history.importGuestHistory(user); user = null;
  assert.equal(history.canRestoreGuestLegacy(), false);
  assert.equal(conversations.loadConversation(), null);
  assert.deepEqual(await history.listHistory(null), []);
});


test('draft-only guest chat resumes after login without inventing answered turns', async () => {
  const history = load('@/lib/conversation-history');
  const snapshot = {sessionId:'',turns:[],draft:'QA unfinished question',selectedIds:[],results:[]};
  history.writeGuestHistory(randomUUID(), snapshot); user = 'user-a';
  const result = await history.importGuestHistory(user);
  const restored = await history.readHistory(user, result.activeId);
  assert.equal(restored.draft, 'QA unfinished question'); assert.deepEqual(restored.turns, []);
});

test('claimed guest chat cannot be edited or archived from a different guest session', async () => {
  const history = load('@/lib/conversation-history'), id = randomUUID();
  history.writeGuestHistory(id, guestSnapshot()); user='user-a';
  dbInterceptor = ({table,action}) => table==='conversations' && action==='upsert' ? {data:null,error:{message:'Outage'}} : null;
  await assert.rejects(history.importGuestHistory(user)); user=null;
  assert.throws(()=>history.writeGuestHistory(id,guestSnapshot('Replacement')), /linked to an account/);
  await assert.rejects(history.archiveHistory(null,id,true), /linked to an account/);
});

test('stale continuation receipt is consumed without redirecting to an old imported chat', () => {
  const history = load('@/lib/conversation-history');
  localStorage.setItem('compass.ask.imported.active.user-a',JSON.stringify({id:randomUUID(),at:Date.now()-600_000}));
  assert.equal(history.takeImportedConversation('user-a'),null);
  assert.equal(localStorage.getItem('compass.ask.imported.active.user-a'),null);
});


test('login plan import rejects a stale expected account before any cloud writes', async () => {
  const saved = load('@/lib/saved');
  await saved.saveRecord({ id:'faculty-login-qa',record_type:'faculty',title:'QA professor',source_url:'https://example.edu/profile' });
  user = 'user-b';
  await assert.rejects(saved.importLocalItems('user-a'), /account changed/);
  assert.equal(tables.saved_items?.length || 0, 0);
  user = null;
  assert.equal((await saved.loadSavedItems()).length,1);
});

test('login plan import keeps browser copy if account changes after cloud acknowledgement', async () => {
  const saved = load('@/lib/saved');
  await saved.saveRecord({ id:'faculty-login-qa',record_type:'faculty',title:'QA professor',source_url:'https://example.edu/profile' });
  user = 'user-a';
  dbInterceptor = ({ table, action }) => {
    if (table === 'saved_items' && action === 'upsert') { user = 'user-b'; return { data: null, error: null }; }
  };
  await assert.rejects(saved.importLocalItems('user-a'), /account changed/);
  user = null;
  assert.equal((await saved.loadSavedItems()).length,1);
});

test('unreadable guest plans cannot be mistaken for empty plans or overwritten', async () => {
  const saved = load('@/lib/saved');
  const record = { id: 'qa-preserve', record_type: 'faculty', title: 'QA', source_url: 'https://example.edu' };
  for (const raw of ['{broken', '{}', '[null]', '[{"id":"qa"}]']) {
    localStorage.setItem('emory-compass-plan', raw);
    await assert.rejects(saved.loadSavedRecordIds(null), /original data has been kept/);
    await assert.rejects(saved.saveRecord(record), /original data has been kept/);
    assert.equal(localStorage.getItem('emory-compass-plan'), raw);
    user = 'user-a';
    await assert.rejects(saved.importLocalItems('user-a'), /original data has been kept/);
    assert.equal(localStorage.getItem('emory-compass-plan'), raw);
    assert.deepEqual(tables, {});
    user = null;
  }
  localStorage.getItem = () => { throw new Error('Storage blocked'); };
  await assert.rejects(saved.loadSavedRecordIds(null), /original data has been kept/);
});

test('plan import preserves items and tasks added or edited by another tab during upload', async () => {
  const saved = load('@/lib/saved'), tasks = load('@/lib/tasks');
  await saved.saveRecord({ id: 'qa-original', record_type: 'faculty', title: 'QA', source_url: 'https://example.edu' });
  const original = (await saved.loadSavedItems())[0];
  await tasks.addTask(original, 'Original task', '2026-11-01');
  user = 'user-a';
  let changed = false;
  dbInterceptor = ({ table, action }) => {
    if (table === 'tasks' && action === 'upsert' && !changed) {
      changed = true;
      const items = JSON.parse(localStorage.getItem('emory-compass-plan'));
      items[0].notes = 'Edited in another tab';
      items.push({ ...original, id: 'new-local', itemId: 'qa-new' });
      localStorage.setItem('emory-compass-plan', JSON.stringify(items));
      const rows = JSON.parse(localStorage.getItem('emory-compass-tasks'));
      rows[0].title = 'Edited task';
      rows.push({ ...rows[0], id: 'new-task', itemId: 'new-local', title: 'New task' });
      localStorage.setItem('emory-compass-tasks', JSON.stringify(rows));
    }
  };
  await saved.importLocalItems('user-a');
  const remaining = JSON.parse(localStorage.getItem('emory-compass-plan'));
  assert.equal(remaining.length, 2);
  assert.equal(remaining[0].notes, 'Edited in another tab');
  const remainingTasks = JSON.parse(localStorage.getItem('emory-compass-tasks'));
  assert.deepEqual(remainingTasks.map(t => t.title), ['Edited task', 'New task']);
  assert.equal(tables.saved_items.length, 1);
  assert.equal(tables.tasks[0].title, 'Original task');
});

test('account saves invalidate other tabs without exposing saved content and tolerate blocked storage', async () => {
  const saved = load('@/lib/saved');
  user = 'user-a';
  const record = { id: 'qa-cross-tab', record_type: 'faculty', title: 'QA', source_url: 'https://example.edu' };
  await saved.saveRecord(record, user);
  const signal = localStorage.getItem(saved.SAVED_ITEMS_CHANGED);
  assert.match(signal, /^[0-9a-f-]{36}$/);
  assert.ok(!signal.includes(user) && !signal.includes(record.id));
  await saved.saveRecord(record, user);
  assert.notEqual(localStorage.getItem(saved.SAVED_ITEMS_CHANGED), signal);
  localStorage.setItem = () => { throw new Error('Storage blocked'); };
  await saved.saveRecord(record, user);
  assert.equal(tables.saved_items.length, 1);
});

test('stale cloud chat save and archive cannot overwrite another tab; copy preserves local draft', async () => {
  user = 'user-a';
  const first = load('@/lib/conversation-history');
  const id = randomUUID(), initial = {sessionId:'',turns:[],draft:'Original',selectedIds:[],results:[]};
  await first.writeHistory(user,id,initial);
  cache = {};
  const second = load('@/lib/conversation-history');
  await second.readHistory(user,id);
  await first.writeHistory(user,id,{...initial,draft:'Changed by first tab'});
  await assert.rejects(second.writeHistory(user,id,{...initial,draft:'Second tab draft'}), second.ConversationConflictError);
  await assert.rejects(second.archiveHistory(user,id,true), second.ConversationConflictError);
  assert.equal(tables.conversations[0].snapshot.draft,'Changed by first tab');
  const copyId = randomUUID();
  await second.writeHistory(user,copyId,{...initial,draft:'Second tab draft'});
  assert.equal(tables.conversations.length,2);
  await second.readHistory(user,id);
  await second.writeHistory(user,id,{...initial,draft:'After explicit reload'});
  assert.equal(tables.conversations[0].snapshot.draft,'After explicit reload');
});

test('new conversation insert never upserts over an existing unknown ID', async () => {
  user = 'user-a';
  const first = load('@/lib/conversation-history');
  const id=randomUUID(), snapshot={sessionId:'',turns:[],draft:'Keep me',selectedIds:[]};
  await first.writeHistory(user,id,snapshot);
  cache = {};
  const unknown = load('@/lib/conversation-history');
  await assert.rejects(unknown.writeHistory(user,id,{...snapshot,draft:'Overwrite'}),unknown.ConversationConflictError);
  assert.equal(tables.conversations[0].snapshot.draft,'Keep me');
});
