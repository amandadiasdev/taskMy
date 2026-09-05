import assert from 'node:assert/strict';
import test from 'node:test';

import { buildNoteLibrary } from '../.test-dist/note-library.js';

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

test('organizes recent notes and category collections', () => {
  const library = buildNoteLibrary(notes, categories);

  assert.deepEqual(
    library.recent.map((note) => note.id),
    [2, 3, 1],
  );
  assert.deepEqual(
    library.collections.map((collection) => ({
      key: collection.key,
      label: collection.label,
      emoji: collection.emoji,
      noteIds: collection.notes.map((note) => note.id),
    })),
    [
      { key: 'category-1', label: 'Pesquisa', emoji: '🔬', noteIds: [3, 1] },
      { key: 'category-2', label: 'Universidade', emoji: '🎓', noteIds: [] },
      { key: 'uncategorized', label: 'Sem categoria', emoji: null, noteIds: [2] },
    ],
  );
});
