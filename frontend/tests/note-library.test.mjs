import assert from 'node:assert/strict';
import test from 'node:test';

import { sortNotes } from '../.test-dist/note-library.js';

const categories = [
  {
    id: 1,
    name: 'Pesquisa',
    color: '#AED9E0',
    emoji: '🔬',
    archived: false,
  },
  {
    id: 2,
    name: 'Universidade',
    color: '#B8F2E6',
    emoji: '🎓',
    archived: false,
  },
];

const notes = [
  {
    id: 1,
    title: 'Referências antigas',
    contentMarkdown: '## Referências',
    categoryId: 1,
    taskId: null,
    pinned: false,
    archived: false,
    createdAt: '2026-09-01T12:00:00+00:00',
    updatedAt: '2026-09-01T12:00:00+00:00',
  },
  {
    id: 2,
    title: 'Ideia recente',
    contentMarkdown: 'Uma ideia sem categoria.',
    categoryId: null,
    taskId: null,
    pinned: false,
    archived: false,
    createdAt: '2026-09-04T12:00:00+00:00',
    updatedAt: '2026-09-04T12:00:00+00:00',
  },
  {
    id: 3,
    title: 'Plano da pesquisa',
    contentMarkdown: '# Plano',
    categoryId: 1,
    taskId: null,
    pinned: true,
    archived: false,
    createdAt: '2026-09-03T12:00:00+00:00',
    updatedAt: '2026-09-03T12:00:00+00:00',
  },
];

test('sorts notes by recent update, title, creation and pinned first', () => {
  const ids = (sort) => sortNotes(notes, sort).map((note) => note.id);
  assert.deepEqual(ids('recent'), [2, 3, 1]);
  assert.deepEqual(ids('title'), [2, 3, 1]);
  assert.deepEqual(ids('created'), [1, 3, 2]);
  assert.deepEqual(ids('pinned'), [3, 2, 1]);
  assert.deepEqual(notes.map((note) => note.id), [1, 2, 3], 'input is not mutated');
});
