import { useEffect, useRef, useState, type FormEvent } from 'react';
import { callBridge, type GiftBridge, type GiftIdea, type GiftPerson } from './bridge';

function emptyGift(personId: number): GiftIdea {
  return { id: 0, person_id: personId, title: '', link: '', observation: '', image_data_url: '' };
}

export function GiftsPage({ bridge, onDirtyChange, initialPersonId }: {
  bridge: GiftBridge | null;
  onDirtyChange: (dirty: boolean) => void;
  initialPersonId?: number | null;
}) {
  const [people, setPeople] = useState<GiftPerson[]>([]);
  const [personId, setPersonId] = useState<number | null>(null);
  const [personName, setPersonName] = useState('');
  const [birthdayDay, setBirthdayDay] = useState('');
  const [birthdayMonth, setBirthdayMonth] = useState('');
  const [renaming, setRenaming] = useState<GiftPerson | null>(null);
  const [gifts, setGifts] = useState<GiftIdea[]>([]);
  const [draft, setDraft] = useState<GiftIdea | null>(null);
  const [original, setOriginal] = useState<GiftIdea | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [preview, setPreview] = useState<GiftIdea | null>(null);
  const previewRef = useRef<HTMLDialogElement>(null);
  const person = people.find(value => value.id === personId);
  const giftDirty = draft !== null && (draft.title !== original?.title || draft.link !== original?.link
    || draft.observation !== original?.observation || draft.image_data_url !== original?.image_data_url);
  const birthday = birthdayMonth || birthdayDay ? `${birthdayMonth.padStart(2, '0')}-${birthdayDay.padStart(2, '0')}` : '';
  const personDirty = personName !== (renaming?.name ?? '') || birthday !== (renaming?.birthday ?? '');
  const dirty = giftDirty || personDirty;

  function fillBirthday(value: string) {
    const [month = '', day = ''] = value.split('-');
    setBirthdayMonth(month ? String(Number(month)) : '');
    setBirthdayDay(day ? String(Number(day)) : '');
  }

  useEffect(() => {
    onDirtyChange(dirty);
    return () => onDirtyChange(false);
  }, [dirty, onDirtyChange]);

  useEffect(() => {
    function beforeUnload(event: BeforeUnloadEvent) {
      if (dirty) { event.preventDefault(); event.returnValue = ''; }
    }
    window.addEventListener('beforeunload', beforeUnload);
    return () => window.removeEventListener('beforeunload', beforeUnload);
  }, [dirty]);

  useEffect(() => {
    if (!bridge) return;
    let ignore = false;
    void callBridge<{ people: GiftPerson[] }>(bridge.list_people).then(response => {
      if (ignore) return;
      if (response.ok) {
        setPeople(response.people);
        setPersonId(response.people.find(item => item.id === initialPersonId)?.id ?? response.people[0]?.id ?? null);
      } else setError(response.error.message);
      setLoading(false);
    });
    return () => { ignore = true; };
  }, [bridge, initialPersonId]);

  useEffect(() => {
    if (!bridge || personId === null) { setGifts([]); return; }
    let ignore = false;
    setLoading(true);
    setGifts([]);
    void callBridge<{ gifts: GiftIdea[] }>(bridge.list_gifts, personId).then(response => {
      if (ignore) return;
      if (response.ok) setGifts(response.gifts);
      else setError(response.error.message);
      setLoading(false);
    });
    return () => { ignore = true; };
  }, [bridge, personId]);

  useEffect(() => {
    if (!preview) return;
    const dialog = previewRef.current;
    const opener = document.activeElement as HTMLElement | null;
    dialog?.showModal();
    return () => { dialog?.close(); opener?.focus(); };
  }, [preview]);

  function discardGift(): boolean {
    return !giftDirty || window.confirm('Descartar as alterações não salvas deste presente?');
  }

  function selectPerson(id: number) {
    if (id === personId || busy) return;
    if (dirty && !window.confirm('Descartar as alterações não salvas em Presentes?')) return;
    setDraft(null); setOriginal(null); setRenaming(null); setPersonName('');
    fillBirthday('');
    setError(''); setNotice(''); setPersonId(id);
  }

  function editGift(gift: GiftIdea) {
    if (!discardGift()) return;
    setDraft({ ...gift }); setOriginal({ ...gift }); setError(''); setNotice('');
    window.setTimeout(() => document.getElementById('gift-title')?.focus(), 0);
  }

  async function savePerson(event: FormEvent) {
    event.preventDefault();
    if (!bridge || busy || !discardGift()) return;
    setBusy(true); setError('');
    try {
      const response = await callBridge<{ person: GiftPerson }>(bridge.save_person, renaming?.id ?? 0, personName, birthday);
      if (!response.ok) { setError(response.error.message); return; }
      setPeople(current => [...current.filter(item => item.id !== response.person.id), response.person]
        .sort((a, b) => a.name.localeCompare(b.name, 'pt-BR')));
      setPersonId(response.person.id); setPersonName(''); setRenaming(null);
      fillBirthday('');
      setDraft(null); setOriginal(null); setNotice('Pessoa salva.');
    } finally { setBusy(false); }
  }

  async function saveGift(event: FormEvent) {
    event.preventDefault();
    if (!bridge || !draft || busy) return;
    setBusy(true); setError('');
    try {
      const response = await callBridge<{ gift: GiftIdea }>(bridge.save_gift, draft.id,
        draft.person_id, draft.title, draft.link, draft.observation, draft.image_data_url);
      if (!response.ok) { setError(response.error.message); return; }
      setGifts(current => [response.gift, ...current.filter(item => item.id !== response.gift.id)]
        .sort((a, b) => b.id - a.id));
      setDraft(null); setOriginal(null); setNotice('Presente salvo.');
    } finally { setBusy(false); }
  }

  async function chooseImage() {
    if (!bridge || busy) return;
    setBusy(true); setError('');
    try {
      const response = await callBridge<{ image: string | null }>(bridge.choose_image);
      if (!response.ok) { setError(response.error.message); return; }
      if (response.image !== null) setDraft(current => current && { ...current, image_data_url: response.image! });
    } finally { setBusy(false); }
  }

  async function remove(kind: 'gift' | 'gift_person', id: number) {
    if (!bridge || busy || !discardGift()) return;
    if (kind === 'gift_person' && personDirty && !window.confirm('Descartar o nome ainda não salvo?')) return;
    setBusy(true); setError('');
    try {
      const response = await callBridge(bridge.move_to_trash, kind, id);
      if (!response.ok) { setError(response.error.message); return; }
      setDraft(null); setOriginal(null);
      if (kind === 'gift') setGifts(current => current.filter(item => item.id !== id));
      else {
        const remaining = people.filter(item => item.id !== id);
        setPeople(remaining); setPersonId(remaining[0]?.id ?? null);
        setPersonName(''); setRenaming(null);
        fillBirthday('');
      }
      setNotice(kind === 'gift' ? 'Presente movido para a lixeira.' : 'Lista movida para a lixeira com seus presentes.');
    } finally { setBusy(false); }
  }

  async function openLink(link: string) {
    if (!bridge) return;
    const response = await callBridge(bridge.open_link, link);
    if (!response.ok) setError(response.error.message);
  }

  return (
    <section className="page-content gifts-page" aria-labelledby="gifts-title">
      <header className="page-header">
        <div><p className="eyebrow">PARA QUEM VOCÊ QUER BEM</p><h1 id="gifts-title">Presentes</h1>
          <p className="gift-intro">Guarde ideias e pequenos detalhes para lembrar na hora de presentear.</p></div>
      </header>
      {!bridge && <p role="alert">Não foi possível conectar a aba Presentes. Reabra o aplicativo atualizado.</p>}
      {error && <p className="bridge-error" role="alert">{error}</p>}
      {notice && <p className="gift-notice" role="status">{notice}</p>}
      <div className="gifts-layout">
        <aside className="gift-people" aria-label="Pessoas queridas">
          <h2>Pessoas queridas</h2>
          <form onSubmit={savePerson}>
            <label htmlFor="gift-person-name">{renaming ? 'Editar pessoa' : 'Nome da pessoa'}</label>
            <input id="gift-person-name" placeholder="Ex.: Ana" value={personName} required
              disabled={!bridge || busy} onChange={event => setPersonName(event.target.value)} />
            <fieldset className="gift-birthday-fields" disabled={!bridge || busy}>
              <legend>Aniversário (opcional)</legend>
              <label htmlFor="gift-birthday-day">Dia
                <input id="gift-birthday-day" type="number" min="1"
                  max={birthdayMonth ? new Date(2000, Number(birthdayMonth), 0).getDate() : 31}
                  required={Boolean(birthdayMonth)} placeholder="Dia" value={birthdayDay}
                  onChange={event => setBirthdayDay(event.target.value)} />
              </label>
              <label htmlFor="gift-birthday-month">Mês
                <select id="gift-birthday-month" required={Boolean(birthdayDay)} value={birthdayMonth}
                  onChange={event => setBirthdayMonth(event.target.value)}>
                  <option value="">Mês</option>
                  {['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'].map((month, index) =>
                    <option key={month} value={index + 1}>{month}</option>)}
                </select>
              </label>
              {(birthdayDay || birthdayMonth) && <button className="text-button" type="button" onClick={() => fillBirthday('')}>Remover data</button>}
              {birthdayMonth === '2' && birthdayDay === '29' && <small className="gift-birthday-help">Na Visão geral, aparece em 28/02 nos anos sem 29/02.</small>}
            </fieldset>
            <button className="secondary-button" disabled={!bridge || busy} type="submit">
              {renaming ? 'Salvar pessoa' : 'Adicionar pessoa'}</button>
            {renaming && <button type="button" className="text-button" disabled={busy}
              onClick={() => { setRenaming(null); setPersonName(''); fillBirthday(''); }}>Cancelar edição</button>}
          </form>
          <ul>{people.map(item => <li key={item.id}>
            <button className="gift-person" type="button" aria-pressed={item.id === personId}
              disabled={busy} onClick={() => selectPerson(item.id)}>
              <span className="gift-avatar" aria-hidden="true">{Array.from(item.name)[0]}</span>
              <span>{item.name}</span>
            </button>
          </li>)}</ul>
          {!loading && people.length === 0 && <p className="gift-help">Adicione alguém para começar sua primeira lista.</p>}
        </aside>
        <div className="gift-list">
          {person ? <>
            <header className="gift-list-header">
              <div><p className="eyebrow">IDEIAS PARA</p><h2>{person.name}</h2>
                <p className="gift-help">{gifts.length} {gifts.length === 1 ? 'ideia guardada' : 'ideias guardadas'}</p>
                {person.birthday && <p className="gift-birthday-label">🎂 Aniversário em {person.birthday.split('-').reverse().join('/')}</p>}</div>
              <div className="gift-actions">
                <button className="gift-list-action" type="button" disabled={busy}
                  title="Editar nome e aniversário" aria-label="Editar nome e aniversário" onClick={() => {
                  if (personDirty && !window.confirm('Descartar o nome ainda não salvo?')) return;
                  setRenaming(person); setPersonName(person.name);
                  fillBirthday(person.birthday);
                  document.getElementById('gift-person-name')?.focus();
                }}>
                  <span className="ui-emoji" aria-hidden="true">✏️</span>
                  Editar
                </button>
                <button className="gift-list-action is-danger" type="button" disabled={busy}
                  title="Mover lista para a lixeira" aria-label="Mover lista para a lixeira"
                  onClick={() => void remove('gift_person', person.id)}>
                  <span className="ui-emoji" aria-hidden="true">🗑️</span>
                  Mover
                </button>
                <button className="primary-button" type="button" disabled={busy || loading}
                  onClick={() => editGift(emptyGift(person.id))}>Adicionar presente</button>
              </div>
            </header>
            {draft && <form className="gift-editor" onSubmit={saveGift}>
              <fieldset disabled={busy}>
                <legend>{draft.id ? 'Editar presente' : 'Nova ideia de presente'}</legend>
                <label htmlFor="gift-title">Nome do presente</label>
                <input id="gift-title" required value={draft.title} placeholder="Ex.: Livro de receitas"
                  onChange={event => setDraft({ ...draft, title: event.target.value })} />
                <label htmlFor="gift-link">Link (opcional)</label>
                <input id="gift-link" type="url" placeholder="https://" value={draft.link}
                  onChange={event => setDraft({ ...draft, link: event.target.value })} />
                <label htmlFor="gift-observation">Observação (opcional)</label>
                <textarea id="gift-observation" rows={3} value={draft.observation}
                  placeholder="Tamanho, cor, uma conversa que você quer lembrar..."
                  onChange={event => setDraft({ ...draft, observation: event.target.value })} />
                <div className="gift-attachment">
                  {draft.image_data_url && <img src={draft.image_data_url} alt="Imagem anexada ao presente" />}
                  <div><button className="secondary-button" type="button" onClick={() => void chooseImage()}>
                    {draft.image_data_url ? 'Trocar imagem' : 'Anexar imagem ou print'}</button>
                    <p className="gift-help">PNG, JPEG ou WebP, até 5 MB.</p>
                    {draft.image_data_url && <button className="text-button" type="button"
                      onClick={() => setDraft({ ...draft, image_data_url: '' })}>Remover imagem</button>}</div>
                </div>
                <div className="gift-actions"><button className="primary-button" type="submit">{busy ? 'Salvando...' : 'Salvar presente'}</button>
                  <button className="secondary-button" type="button" onClick={() => {
                    if (discardGift()) { setDraft(null); setOriginal(null); }
                  }}>Cancelar</button>
                  {giftDirty && <span className="gift-help">Alterações não salvas</span>}</div>
              </fieldset>
            </form>}
            {loading ? <p role="status">Carregando presentes...</p> : gifts.length === 0 && !draft ? (
              <div className="gift-empty"><span className="ui-emoji" aria-hidden="true">💝</span><h3>Uma ideia já é um começo</h3>
                <p>Adicione o primeiro presente para {person.name}. Um nome é suficiente para começar.</p></div>
            ) : <div className="gift-grid">{gifts.map(gift => <article className="gift-card" key={gift.id}>
              {gift.image_data_url && <button className="gift-image-button" type="button"
                aria-label={`Ampliar imagem de ${gift.title}`} onClick={() => setPreview(gift)}>
                <img src={gift.image_data_url} alt={`Ideia de presente: ${gift.title}`} loading="lazy" /></button>}
              <div className="gift-card-content"><h3>{gift.title}</h3>
                {gift.observation && <p className="gift-observation">{gift.observation}</p>}
                {gift.link && <button className="gift-link" type="button" title={gift.link}
                  onClick={() => void openLink(gift.link)}>Abrir link ↗</button>}
                <div className="gift-actions">
                  <button className="secondary-button" type="button" aria-label={`Editar presente ${gift.title}`}
                    disabled={busy} onClick={() => editGift(gift)}>Editar</button>
                  <button className="text-button" type="button" aria-label={`Mover presente ${gift.title} para a lixeira`}
                    disabled={busy} onClick={() => void remove('gift', gift.id)}>Mover para a lixeira</button>
                </div>
              </div>
            </article>)}</div>}
          </> : <div className="gift-empty"><span className="ui-emoji" aria-hidden="true">💝</span><h2>Carinho em forma de ideias</h2>
            <p>Crie uma lista para cada pessoa querida e reúna os presentes que têm a cara dela.</p></div>}
        </div>
      </div>
      {preview && <dialog ref={previewRef} className="gift-preview" aria-labelledby="gift-preview-title"
        onCancel={() => setPreview(null)}>
        <div className="gift-list-header"><h2 id="gift-preview-title">{preview.title}</h2>
          <button className="secondary-button" type="button" onClick={() => setPreview(null)}>Fechar imagem</button></div>
        <img src={preview.image_data_url} alt={preview.title} />
      </dialog>}
    </section>
  );
}
