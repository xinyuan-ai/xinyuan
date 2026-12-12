import type { Translations } from '@/i18n'
import { Archive, type IconComponent } from '@/lib/icons'

export const BACKUP_SETTINGS_HREF = '/settings?tab=backup'

/** The old `/move-to-cloud?agent=<name>` route (the portal's `hermes://open/move-to-cloud` link)
 *  → Settings ▸ Backup. Transfer to Hermes Cloud was removed in v1.0.0-xinyuan.2 (it signed in
 *  through a Nous Portal account), so the agent it names is no longer preselected anywhere. */
export function backupSettingsHrefForLegacy(_search: string): string {
  return BACKUP_SETTINGS_HREF
}

export interface BackupPaletteEntry {
  icon: IconComponent
  id: string
  keywords: string[]
  label: string
}

/** The ⌘K row that opens Settings ▸ Backup. */
export function backupPaletteEntries(t: Translations): BackupPaletteEntry[] {
  const copy = t.settings.backup

  return [
    {
      icon: Archive,
      id: 'backup-agent',
      keywords: ['backup', 'export', 'archive', 'save', 'download', 'settings'],
      label: copy.backupCommand
    }
  ]
}
