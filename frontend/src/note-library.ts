import type { Note } from './bridge';

export type NoteSort = 'recent' | 'title' | 'created' | 'pinned';

export const noteSortLabels: Record<NoteSort, string> = {
  recent: 'Atualização recente',
  pinned: 'Fixadas primeiro',
  title: 'Título',
  created: 'Mais antigas',
};

export function sortNotes(notes: Note[], sort: NoteSort): Note[] {
  const byRecent = (first: Note, second: Note) =>
    second.updatedAt.localeCompare(first.updatedAt);
  return [...notes].sort((first, second) => {
    if (sort === 'title') return first.title.localeCompare(second.title, 'pt-BR');
    if (sort === 'created') return first.createdAt.localeCompare(second.createdAt);
    if (sort === 'pinned' && first.pinned !== second.pinned) return first.pinned ? -1 : 1;
    return byRecent(first, second);
  });
}
