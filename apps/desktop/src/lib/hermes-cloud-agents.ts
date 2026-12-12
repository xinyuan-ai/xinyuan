/**
 * File backup for Settings ▸ Backup: `hermes backup` of the whole home, then a save of the
 * archive. The Hermes Cloud half of this module (the Nous Portal sign-in, the agent list, the
 * silent sign-in to one agent) was removed in v1.0.0-xinyuan.2 with Transfer to Hermes Cloud:
 * it signed in through a Nous Portal account, which Xinyuan no longer offers.
 */

import { hermesApiAs } from '@/api/client'
import { runBackup, type TransferEndpoint, type TransferRequestFn } from '@/lib/agent-transfer'

export const transferRequest: TransferRequestFn = (owner, req) => hermesApiAs(owner, req)

export interface BackupResult {
  /** Where the archive sits on the backend that wrote it. */
  archive: string
  /** True once the user saved a copy (a canceled save dialog leaves it on the backend only). */
  saved: boolean
}

function bridge() {
  const desktop = typeof window === 'undefined' ? undefined : window.hermesDesktop

  if (!desktop?.api) {
    throw new Error('Hermes desktop bridge unavailable')
  }

  return desktop
}

/** `hermes backup` of the whole Hermes home on `owner`, then a save of the archive. */
export async function backup(owner: TransferEndpoint, onLine?: (line: string) => void): Promise<BackupResult> {
  const archive = await runBackup(transferRequest, owner, onLine)
  const save = bridge().saveGatewayFile

  if (!save) {
    return { archive, saved: false }
  }

  // The backup route serves the archive from the host that wrote it; /api/fs/download would read
  // the profile's SSH workspace instead.
  const result = await save({
    ...owner,
    downloadPath: `/api/ops/backup/download?archive=${encodeURIComponent(archive)}`,
    path: archive,
    suggestedName: archive.split(/[\\/]/).pop()
  })

  return { archive, saved: result.saved }
}
