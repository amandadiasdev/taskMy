import { useEffect, useState, type FormEvent } from 'react';

import {
  callBridge,
  type BackupBridge,
  type BackupFile,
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
