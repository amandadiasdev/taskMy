import type { Category, Note } from './bridge';

export type NoteCollection = {
  key: string;
  label: string;
  color: string | null;
  emoji: string | null;
  notes: Note[];
};

export type NoteLibrary = {
  recent: Note[];
  collections: NoteCollection[];
};

export function buildNoteLibrary(
  notes: Note[],
  categories: Category[],
): NoteLibrary {
  const orderedNotes = [...notes].sort((first, second) =>
    second.updatedAt.localeCompare(first.updatedAt),
  );
  const collections: NoteCollection[] = categories.map((category) => ({
    key: `category-${category.id}`,
    label: category.name,
    color: category.color,
    emoji: category.emoji,
    notes: orderedNotes.filter((note) => note.categoryId === category.id),
  }));

  collections.push({
    key: 'uncategorized',
    label: 'Sem categoria',
    color: null,
    emoji: null,
    notes: orderedNotes.filter((note) => note.categoryId === null),
  });

  return {
    recent: orderedNotes.slice(0, 5),
    collections,
  };
}
