// Settings ▸ Backup; `Translations.settings.backup`.
export interface BackupTransferTranslations {
  intro: string
  /** ⌘K row that opens this page. */
  backupCommand: string
  backupTitle: string
  backupHelp: string
  /** Why backup is off on a machine whose settings live in remote configuration. */
  unavailableHere: string
  backup: string
  backupRunning: string
  backupSaved: string
  backupKept: (path: string) => string
  backupFailed: string
}
