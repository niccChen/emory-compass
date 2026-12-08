const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const source = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/catalog-search.ts'), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
const compiled = { exports: {} };
new Function('exports', 'module', source)(compiled.exports, compiled);
const { matchesCatalogQuery } = compiled.exports;
const catalog = JSON.parse(fs.readFileSync(path.join(__dirname, '../../backend/data/seed_catalog.json'), 'utf8'));
const record = (summary) => ({ title: '', department: '', summary, tags: [] });

test('NLP finds the same catalog faculty as its full name, including Jinho Choi', () => {
  const ids = (query) => catalog.filter(r => r.record_type === 'faculty' && matchesCatalogQuery(r, query)).map(r => r.id);
  assert.deepEqual(ids(' NLP '), ids('natural language processing'));
  assert.ok(ids('nlp').some(id => id.includes('jinho')));
});

test('research abbreviations match full names in either direction', () => {
  for (const [short, full] of [['AI', 'artificial intelligence'], ['ML', 'machine learning'],
    ['LLM', 'large language model'], ['HCI', 'human-computer interaction']]) {
    assert.ok(matchesCatalogQuery(record(full), short));
    assert.ok(matchesCatalogQuery(record(short), full));
  }
  assert.ok(matchesCatalogQuery(record('LLM evaluation'), 'large language model evaluation'));
  assert.ok(matchesCatalogQuery(record('large language models'), 'LLMs'));
});

test('short acronyms do not match letters inside unrelated words', () => {
  assert.equal(matchesCatalogQuery(record('paid training and email'), 'AI'), false);
  assert.equal(matchesCatalogQuery(record('HTML workshop'), 'ML'), false);
});

test('ordinary searches, names, tags and whitespace remain usable', () => {
  assert.ok(matchesCatalogQuery(record('Handshake internship resources'), 'handshake'));
  assert.ok(matchesCatalogQuery({ ...record(''), title: 'Jinho Choi' }, 'choi'));
  assert.ok(matchesCatalogQuery({ ...record(''), tags: ['natural language processing'] }, 'nlp'));
  assert.ok(matchesCatalogQuery(record('natural   language processing'), 'natural language'));
  assert.ok(matchesCatalogQuery(record('anything'), '   '));
  assert.equal(matchesCatalogQuery(record('biology'), 'consulting'), false);
});
