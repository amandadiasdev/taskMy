import type { SearchResult } from './bridge';

export function GlobalSearchPage({
  query,
  results,
  loading,
}: {
  query: string;
  results: SearchResult[];
  loading: boolean;
}) {
  const taskCount = results.filter((result) => result.kind === 'task').length;
  const noteCount = results.length - taskCount;

  return (
    <section className="global-search-page" aria-labelledby="search-page-title">
      <header className="page-header search-page-header">
        <div>
          <p className="eyebrow">TAREFAS E NOTAS</p>
          <h1 id="search-page-title">Busca global</h1>
        </div>
        {query && !loading && (
          <span className="data-pill">
            {results.length} resultado(s)
          </span>
        )}
      </header>

      {loading ? (
        <p className="search-empty-state" role="status">
          Buscando nos dados locais...
        </p>
      ) : results.length > 0 ? (
        <>
          <p className="search-summary">
            Resultados para <strong>“{query}”</strong>: {taskCount} tarefa(s) e{' '}
            {noteCount} nota(s).
          </p>
          <ul className="global-search-results">
            {results.map((result) => (
              <li key={`${result.kind}-${result.id}`}>
                <article className="global-search-result">
                  <span className={`result-kind is-${result.kind}`}>
                    {result.kind === 'task' ? 'Tarefa' : 'Nota'}
                  </span>
                  <strong>{result.title}</strong>
                </article>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="search-empty-state" role="status">
          Nenhuma tarefa ou nota encontrada para <strong>“{query}”</strong>.
        </p>
      )}
    </section>
  );
}
