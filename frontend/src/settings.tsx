import { DataTransfer } from './data-transfer';
import { useEffect, useState, type FormEvent } from 'react';

import {
  callBridge,
  type BackupBridge,
  type BackupFile,
  type BackupManifest,
  type BackupRestoration,
  type BackupSettings,
  type Category,
  type Theme,
  type WorkspaceBridge,
} from './bridge';

type CategorySettingsProps = {
  categories: Category[];
  onCreate: (name: string, color: string, emoji: string) => Promise<boolean>;
  onUpdate: (
    categoryId: number,
    name: string,
    color: string,
    emoji: string,
  ) => Promise<boolean>;
  onArchive: (categoryId: number) => Promise<boolean>;
  onRestore: (categoryId: number) => Promise<boolean>;
};

type AppearanceSettingsProps = {
  theme: Theme;
  available: boolean;
  onChange: (theme: Theme) => Promise<void>;
};

function formatDateTime(value: string | null): string {
  if (!value) return 'Ainda não realizado';
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value));
}

function AppearanceSettings({
  theme,
  available,
  onChange,
}: AppearanceSettingsProps) {
  const [saving, setSaving] = useState(false);

  async function handleChange(nextTheme: Theme) {
    if (saving || nextTheme === theme) return;
    setSaving(true);
    try {
      await onChange(nextTheme);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section
      className="settings-card appearance-settings"
      aria-labelledby="appearance-settings-title"
    >
      <div className="settings-card-heading">
        <div>
          <p className="eyebrow">APARÊNCIA</p>
          <h2 id="appearance-settings-title">Tema do aplicativo</h2>
        </div>
        {saving && <span className="theme-saving">Salvando...</span>}
      </div>
      <p className="settings-description">
        Escolha as cores que deixam o taskMy mais confortável para você.
      </p>

      <fieldset className="theme-options" disabled={!available || saving}>
        <legend className="sr-only">Tema do aplicativo</legend>
        <label className={`theme-option ${theme === 'light' ? 'is-selected' : ''}`}>
          <input
            id="theme-light"
            type="radio"
            name="theme"
            value="light"
            checked={theme === 'light'}
            onChange={() => void handleChange('light')}
          />
          <span className="theme-preview theme-preview-light" aria-hidden="true">
            <span />
            <span />
          </span>
          <span className="theme-option-copy">
            <strong>Claro</strong>
            <small>Fundo leve e luminoso</small>
          </span>
        </label>

        <label className={`theme-option ${theme === 'dark' ? 'is-selected' : ''}`}>
          <input
            id="theme-dark"
            type="radio"
            name="theme"
            value="dark"
            checked={theme === 'dark'}
            onChange={() => void handleChange('dark')}
          />
          <span className="theme-preview theme-preview-dark" aria-hidden="true">
            <span />
            <span />
          </span>
          <span className="theme-option-copy">
            <strong>Escuro</strong>
            <small>Fundo suave para pouca luz</small>
          </span>
        </label>
      </fieldset>
    </section>
  );
}

function CategorySettings({
  categories,
  onCreate,
  onUpdate,
  onArchive,
  onRestore,
}: CategorySettingsProps) {
  const [name, setName] = useState('');
  const [color, setColor] = useState('#7A8B99');
  const [emoji, setEmoji] = useState('📁');
  const [editingId, setEditingId] = useState<number | null>(null);

  function beginEdit(category: Category) {
    setEditingId(category.id);
    setName(category.name);
    setColor(category.color);
    setEmoji(category.emoji);
  }

  function cancelEdit() {
    setEditingId(null);
    setName('');
    setColor('#7A8B99');
    setEmoji('📁');
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const succeeded =
      editingId === null
        ? await onCreate(name, color, emoji)
        : await onUpdate(editingId, name, color, emoji);
    if (succeeded) cancelEdit();
  }

  async function handleArchive(category: Category) {
    if (!window.confirm(`Arquivar a categoria ${category.name}?`)) return;
    await onArchive(category.id);
    if (editingId === category.id) cancelEdit();
  }

  return (
    <section
      className="settings-card category-settings"
      aria-labelledby="category-settings-title"
    >
      <div className="settings-card-heading">
        <div>
          <p className="eyebrow">ORGANIZAÇÃO</p>
          <h2 id="category-settings-title">Categorias e labels</h2>
        </div>
        {editingId !== null && (
          <button className="text-button" type="button" onClick={cancelEdit}>
            Cancelar edição
          </button>
        )}
      </div>
      <p className="settings-description">
        Use uma categoria principal para organizar tarefas e notas. Categorias
        arquivadas permanecem no histórico, mas deixam de aparecer em novos itens.
      </p>

      <form className="category-settings-form" onSubmit={handleSubmit}>
        <label htmlFor="category-name">
          <span>Nome</span>
          <input
            id="category-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Nova categoria"
          />
        </label>
        <label htmlFor="category-color">
          <span>Cor</span>
          <input
            id="category-color"
            type="color"
            value={color}
            onChange={(event) => setColor(event.target.value)}
          />
        </label>
        <label htmlFor="category-emoji">
          <span>Emoji</span>
          <input
            id="category-emoji"
            className="category-emoji-input"
            value={emoji}
            maxLength={8}
            onChange={(event) => setEmoji(event.target.value)}
            placeholder="📁"
            aria-label="Emoji da categoria"
          />
        </label>
        <button className="primary-button" type="submit">
          {editingId === null ? 'Adicionar categoria' : 'Salvar categoria'}
        </button>
      </form>

      <ul className="category-settings-list">
        {categories.map((category) => (
          <li key={category.id}>
            <span className="category-settings-name">
              <span className="category-settings-emoji" aria-hidden="true">
                {category.emoji}
              </span>
              <span
                className="category-swatch"
                style={{ backgroundColor: category.color }}
                aria-hidden="true"
              />
              <strong>{category.name}{category.archived ? " (arquivada)" : ""}</strong>
            </span>
            <span className="category-settings-actions">
              <button type="button" onClick={() => beginEdit(category)}>
                Editar
              </button>
              <button
                type="button"
                onClick={() => category.archived ? void onRestore(category.id) : void handleArchive(category)}
              >
                {category.archived ? 'Restaurar categoria' : 'Arquivar'}
              </button>
            </span>
          </li>
        ))}
      </ul>
      {categories.length === 0 && (
        <p className="category-empty">Nenhuma categoria ativa.</p>
      )}
    </section>
  );
}

export function SettingsPage({
  workspace, applicationVersion, onDataChanged, onRestoreCategory,
  bridge,
  theme,
  appearanceAvailable,
  onThemeChange,
  categories,
  onCreateCategory,
  onUpdateCategory,
  onArchiveCategory,
  onRestored,
}: {
  workspace: WorkspaceBridge | null;
  applicationVersion: string;
  onDataChanged: () => Promise<void>;
  onRestoreCategory: (id: number) => Promise<boolean>;
  bridge: BackupBridge | null;
  theme: Theme;
  appearanceAvailable: boolean;
  onThemeChange: AppearanceSettingsProps['onChange'];
  categories: Category[];
  onCreateCategory: CategorySettingsProps['onCreate'];
  onUpdateCategory: CategorySettingsProps['onUpdate'];
  onArchiveCategory: CategorySettingsProps['onArchive'];
  onRestored: () => Promise<void>;
}) {
  const [settings, setSettings] = useState<BackupSettings | null>(null);
  const [automaticEnabled, setAutomaticEnabled] = useState(true);
  const [directory, setDirectory] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [creating, setCreating] = useState(false);
  const [restorePath, setRestorePath] = useState('');
  const [validatedManifest, setValidatedManifest] =
    useState<BackupManifest | null>(null);
  const [validating, setValidating] = useState(false);
  const [restoring, setRestoring] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (!bridge) {
      setLoading(false);
      return;
    }

    let active = true;
    setLoading(true);
    void callBridge<{ settings: BackupSettings }>(bridge.get_settings)
      .then((response) => {
        if (!active) return;
        if (!response.ok) {
          setError(response.error.message);
          return;
        }
        setSettings(response.settings);
        setAutomaticEnabled(response.settings.automaticEnabled);
        setDirectory(response.settings.directory);
        setError('');
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(
          reason instanceof Error
            ? reason.message
            : 'Não foi possível carregar as configurações de backup.',
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

  return () => {
      active = false;
    };
  }, [bridge]);

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!bridge) return;

    setSaving(true);
    setMessage('');
    try {
      const response = await callBridge<{ settings: BackupSettings }>(
        bridge.update_settings,
        automaticEnabled,
        directory,
      );
      if (!response.ok) {
        setError(response.error.message);
        return;
      }
      setSettings(response.settings);
      setDirectory(response.settings.directory);
      setError('');
      setMessage('Configurações de backup salvas.');
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : 'Não foi possível salvar as configurações.',
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleCreateBackup() {
    if (!bridge) return;

    setCreating(true);
    setMessage('');
    try {
      const response = await callBridge<{ backup: BackupFile }>(
        bridge.create_backup_now,
      );
      if (!response.ok) {
        setError(response.error.message);
        return;
      }
      setError('');
      setMessage(`Backup criado em ${response.backup.path}`);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : 'Não foi possível criar o backup.',
      );
    } finally {
      setCreating(false);
    }
  }

  async function handleValidateBackup() {
    if (!bridge || !restorePath.trim()) return;

    setValidating(true);
    setValidatedManifest(null);
    setMessage('');
    try {
      const response = await callBridge<{ manifest: BackupManifest }>(
        bridge.validate_backup,
        restorePath.trim(),
      );
      if (!response.ok) {
        setError(response.error.message);
        return;
      }
      setValidatedManifest(response.manifest);
      setError('');
      setMessage('Backup validado. Confira os dados antes de restaurar.');
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : 'Não foi possível validar o backup.',
      );
    } finally {
      setValidating(false);
    }
  }

  async function handleRestoreBackup() {
    if (!bridge || !validatedManifest) return;

    const confirmed = window.confirm(
      'Esta restauração substituirá os dados locais atuais. O taskMy criará ' +
        'uma cópia de recuperação antes da troca. Deseja continuar?',
    );
    if (!confirmed) return;

    setRestoring(true);
    setMessage('');
    try {
      const response = await callBridge<{
        restoration: BackupRestoration;
      }>(bridge.restore_backup, restorePath.trim(), true);
      if (!response.ok) {
        setError(response.error.message);
        return;
      }
      await onRestored();
      setError('');
      setValidatedManifest(null);
      setRestorePath('');
      setMessage(
        'Backup restaurado. A base anterior foi preservada em ' +
          response.restoration.recoveryBackup.path,
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : 'Não foi possível restaurar o backup.',
      );
    } finally {
      setRestoring(false);
    }
  }

    async function choosePath(kind: string) {
    if (!workspace) return;
    const response = await callBridge<{path: string}>(workspace.choose_path, kind);
    if (!response.ok) { setError(response.error.message); return; }
    if (!response.path) return;
    if (kind === 'directory') setDirectory(response.path);
    else { setRestorePath(response.path); setValidatedManifest(null); }
  }

  return (
    <section
      className="page-content settings-page"
      aria-labelledby="settings-title"
    >
      <header className="page-header settings-header">
        <div>
          <p className="eyebrow">PREFERÊNCIAS DO APLICATIVO</p>
          <h1 id="settings-title">Configurações</h1>
          <p>
            Escolha a aparência, organize categorias e controle como os dados
            locais são protegidos.
          </p>
        </div>
      </header>

      {loading ? (
        <p className="settings-state" role="status">
          Carregando configurações...
        </p>
      ) : (
        <div className="settings-layout">
          <div className="settings-main">
            <AppearanceSettings
              theme={theme}
              available={appearanceAvailable}
              onChange={onThemeChange}
            />
            <CategorySettings
              categories={categories}
              onCreate={onCreateCategory}
              onUpdate={onUpdateCategory}
              onArchive={onArchiveCategory}
              onRestore={onRestoreCategory}
            />
            <form className="settings-card" onSubmit={handleSave}>
              <div className="settings-card-heading">
                <div>
                  <p className="eyebrow">BACKUP AUTOMÁTICO</p>
                  <h2>Cópia semanal</h2>
                </div>
                <label className="backup-switch">
                  <input
                    type="checkbox"
                    checked={automaticEnabled}
                    onChange={(event) =>
                      setAutomaticEnabled(event.target.checked)
                    }
                    disabled={!bridge}
                  />
                  <span>{automaticEnabled ? 'Ativado' : 'Desativado'}</span>
                </label>
              </div>

              <p className="settings-description">
                O taskMy verifica o último backup ao abrir e enquanto permanece
                em execução. Com o aplicativo fechado, nenhuma tarefa fica
                rodando em segundo plano.
              </p>

              {workspace && <button className="secondary-button" type="button" onClick={() => void choosePath('directory')}>Escolher pasta de backups</button>}
              <label className="backup-directory" htmlFor="backup-directory">
                <span>Pasta dos backups</span>
                <input
                  id="backup-directory"
                  value={directory}
                  onChange={(event) => setDirectory(event.target.value)}
                  placeholder="/caminho/para/backups"
                  disabled={!bridge}
                />
              </label>

              <div className="backup-policy" aria-label="Política de backup">
                <div>
                  <strong>{settings?.intervalDays ?? 7} dias</strong>
                  <span>entre backups</span>
                </div>
                <div>
                  <strong>{settings?.retentionCount ?? 8}</strong>
                  <span>cópias automáticas</span>
                </div>
                <div>
                  <strong>
                    {formatDateTime(settings?.lastAutomaticBackupAt ?? null)}
                  </strong>
                  <span>último automático</span>
                </div>
              </div>

              <div className="settings-actions">
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => void handleCreateBackup()}
                  disabled={!bridge || creating}
                >
                  {creating ? 'Criando...' : 'Criar backup agora'}
                </button>
                <button
                  className="primary-button"
                  type="submit"
                  disabled={!bridge || saving}
                >
                  {saving ? 'Salvando...' : 'Salvar configurações'}
                </button>
              </div>
            </form>

            <section
              className="settings-card restoration-card"
              aria-labelledby="restoration-title"
            >
              <div className="settings-card-heading">
                <div>
                  <p className="eyebrow">RESTAURAÇÃO</p>
                  <h2 id="restoration-title">Substituir a base local</h2>
                </div>
                <span className="restoration-warning">Requer confirmação</span>
              </div>

              <p className="settings-description">
                Valide um pacote antes de restaurar. A operação não mescla
                dados: ela preserva uma cópia recuperável da base atual e
                depois a substitui pelo backup escolhido.
              </p>

              {workspace && <button className="secondary-button" type="button" onClick={() => void choosePath('backup')}>Selecionar arquivo de backup</button>}
              <label className="backup-directory" htmlFor="restore-path">
                <span>Arquivo de backup</span>
                <input
                  id="restore-path"
                  value={restorePath}
                  onChange={(event) => {
                    setRestorePath(event.target.value);
                    setValidatedManifest(null);
                  }}
                  placeholder="/caminho/arquivo.taskmy-backup"
                  disabled={!bridge || restoring || validating}
                />
              </label>

              {validatedManifest && (
                <dl className="restoration-preview">
                  <div>
                    <dt>Criado em</dt>
                    <dd>{formatDateTime(validatedManifest.createdAt)}</dd>
                  </div>
                  <div>
                    <dt>Tipo</dt>
                    <dd>{validatedManifest.kind}</dd>
                  </div>
                  <div>
                    <dt>Versão do app</dt>
                    <dd>{validatedManifest.applicationVersion}</dd>
                  </div>
                  <div>
                    <dt>Esquema</dt>
                    <dd>{validatedManifest.schemaVersion}</dd>
                  </div>
                </dl>
              )}

              <div className="settings-actions restoration-actions">
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => void handleValidateBackup()}
                  disabled={
                    !bridge ||
                    !restorePath.trim() ||
                    validating ||
                    restoring
                  }
                >
                  {validating ? 'Validando...' : 'Validar backup'}
                </button>
                <button
                  className="danger-button"
                  type="button"
                  onClick={() => void handleRestoreBackup()}
                  disabled={!bridge || !validatedManifest || restoring}
                >
                  {restoring ? 'Restaurando...' : 'Restaurar backup'}
                </button>
              </div>
            </section>
          </div>

          <aside className="backup-guidance" aria-labelledby="backup-help-title">
            <span className="backup-guidance-icon ui-emoji" aria-hidden="true">🏠</span>
            <h2 id="backup-help-title">Onde salvar?</h2>
            <p>
              A pasta padrão ajuda em caso de corrupção ou alteração acidental.
              Para se proteger contra perda do computador ou do disco, escolha
              uma pasta em uma unidade externa.
            </p>
            <p>
              Backup não é sincronização. Cada instalação continua com sua
              própria base de dados.
            </p>
          </aside>
        </div>
      )}

      {message && <p className="settings-message" role="status">{message}</p>}
      {error && <p className="settings-error" role="alert">{error}</p>}
      {workspace && <DataTransfer bridge={workspace} onChanged={onDataChanged} />}
      <section className="settings-card"><h2>Sobre o taskMy</h2><p>Versão {applicationVersion || 'em desenvolvimento'} · Linux</p><p>Aplicativo pessoal e offline. Seus dados ficam neste computador.</p><h3>Atalhos</h3><ul><li>Ctrl + K: buscar</li><li>Ctrl + Shift + N: nova tarefa</li><li>Ctrl + Shift + M: nova nota</li><li>Ctrl + Alt + ← ou →: navegar entre semanas</li><li>Ctrl + Shift + S: iniciar ou pausar a tarefa aberta</li><li>Ctrl + Shift + Enter: concluir ou reabrir a tarefa aberta</li><li>Esc: fechar detalhes</li></ul></section>
    </section>
  );
}
