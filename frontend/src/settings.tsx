import { useEffect, useState, type FormEvent } from 'react';

import {
  callBridge,
  type BackupBridge,
  type BackupFile,
  type BackupManifest,
  type BackupRestoration,
  type BackupSettings,
} from './bridge';

function formatDateTime(value: string | null): string {
  if (!value) return 'Ainda não realizado';
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value));
}

export function SettingsPage({ bridge }: { bridge: BackupBridge | null }) {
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
    if (!bridge) return;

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

  return (
    <section
      className="page-content settings-page"
      aria-labelledby="settings-title"
    >
      <header className="page-header settings-header">
        <div>
          <p className="eyebrow">DADOS LOCAIS</p>
          <h1 id="settings-title">Backups</h1>
          <p>
            Proteja a base local com cópias automáticas e backups manuais.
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
                  disabled={!bridge || restoring}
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
            <span className="backup-guidance-icon" aria-hidden="true">⌂</span>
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
    </section>
  );
}
