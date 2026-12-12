import type { BackupTransferTranslations } from './types_backup_transfer'

// Settings ▸ Backup, composed by en.ts as `settings.backup`.
// Transfer to Hermes Cloud was removed in v1.0.0-xinyuan.2: it signed in
// through a Nous Portal account, which Xinyuan no longer offers. Only the
// file backup (Nous-independent) remains.
export const enBackupTransfer: BackupTransferTranslations = {
  intro: 'Save this agent to a file.',
  backupCommand: 'Back up this agent',
  backupTitle: 'Back up this agent',
  backupHelp:
    'One file with everything: every profile, settings, memory, skills, schedules, chat history and keys. Keep it private.',
  unavailableHere:
    'Not available for this agent: its settings live in remote configuration instead of a settings file on its machine, and backup copies that file.',
  backup: 'Back up',
  backupRunning: 'Backing up…',
  backupSaved: 'Saved.',
  backupKept: path => `Kept on the agent at ${path}`,
  backupFailed: 'The backup did not finish'
}
