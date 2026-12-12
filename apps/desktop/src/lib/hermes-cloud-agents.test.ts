// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest'

import { backup } from './hermes-cloud-agents'

afterEach(() => vi.unstubAllGlobals())

describe('backup', () => {
  it('saves the archive through the backup route of the backend that wrote it', async () => {
    const owner = { connectionId: 'ssh-1', profile: 'coder' }
    const archive = '/home/u/.hermes/profiles/coder/backups/hermes-backup.zip'

    const api = vi.fn(async (req: { path: string }) =>
      req.path === '/api/ops/backup' ? { archive, name: 'backup' } : { exit_code: 0, lines: [], running: false }
    )

    const saveGatewayFile = vi.fn(async () => ({ saved: true }))
    vi.stubGlobal('hermesDesktop', { api, saveGatewayFile })
    vi.useFakeTimers()

    try {
      const pending = backup(owner)
      await vi.runAllTimersAsync()
      await expect(pending).resolves.toEqual({ archive, saved: true })
    } finally {
      vi.useRealTimers()
    }

    expect(api.mock.calls.every(([req]) => (req as { connectionId?: string }).connectionId === 'ssh-1')).toBe(true)
    expect(saveGatewayFile).toHaveBeenCalledWith({
      connectionId: 'ssh-1',
      downloadPath: `/api/ops/backup/download?archive=${encodeURIComponent(archive)}`,
      path: archive,
      profile: 'coder',
      suggestedName: 'hermes-backup.zip'
    })
  })
})
