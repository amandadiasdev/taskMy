export function toIsoDate(value: Date): string {
  const year = String(value.getFullYear()).padStart(4, '0');
  const month = String(value.getMonth() + 1).padStart(2, '0');
  const day = String(value.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export function elapsedSeconds(
  createdAt: string | null,
  completedAt: string | null,
  completed: boolean,
  now: number,
): number | null {
  if (!createdAt || (completed && !completedAt)) return null;
  const end = completedAt ? Date.parse(completedAt) : now;
  const duration = end - Date.parse(createdAt);
  return Number.isFinite(duration) ? Math.max(0, Math.floor(duration / 1000)) : null;
}

export function formatElapsedTime(totalSeconds: number | null): string {
  if (totalSeconds === null) return 'Indisponível';
  if (totalSeconds < 60) return 'Menos de 1 min';
  const totalMinutes = Math.floor(totalSeconds / 60);
  const days = Math.floor(totalMinutes / 1440);
  const hours = Math.floor(totalMinutes % 1440 / 60);
  const minutes = totalMinutes % 60;
  if (days > 0) {
    return `${days} ${days === 1 ? 'dia' : 'dias'}${hours ? ` ${hours}h` : ''}${minutes ? ` ${minutes}min` : ''}`;
  }
  return hours > 0 ? `${hours}h ${minutes}min` : `${minutes} min`;
}
