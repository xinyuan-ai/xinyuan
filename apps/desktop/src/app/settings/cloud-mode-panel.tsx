import { type ReactNode, useCallback, useState } from 'react'

import { Button } from '@/components/ui/button'
import { ConfirmDialog } from '@/components/ui/confirm-dialog'
import type { DesktopRegistryConnection } from '@/global'
import { useI18n } from '@/i18n'
import { Check, Loader2 } from '@/lib/icons'
import { notifyError } from '@/store/notifications'

import { disconnectSavedConnection } from './disconnect-connection'
import { ListRow, Pill } from './primitives'
import { SettingsCard } from './settings-card'

/** A saved Cloud machine row queued for Remove confirmation. */
export interface CloudDisconnectTarget {
  connectionId: string
  label: string
}

/** Switching to a saved Cloud row: which one is live in this window, which is mid-switch, and how.
 *  A sleeping machine needs nothing first: the dial itself wakes it. */
export interface CloudUseMachine {
  activeConnectionId: null | string
  connectingId: null | string
  disconnectingId?: null | string
  onDisconnect?: (target: CloudDisconnectTarget) => void
  onUse: (connectionId: string, url?: string) => void
}

interface CloudModePanelProps extends CloudUseMachine {
  /** A pending browser re-sign-in for a saved row (native Desktop), shown above the list. */
  pending?: ReactNode
  /** This window's registry: Use machine selects only rows of it. */
  connections: DesktopRegistryConnection[]
}

/** "Current" for the live row, else Switch to this gateway. */
export function UseMachineAction({
  connectionId,
  url,
  use
}: {
  connectionId: string
  url?: string
  use: CloudUseMachine
}) {
  const { t } = useI18n()
  const s = t.settings.connections

  if (use.activeConnectionId === connectionId) {
    return (
      <Pill tone="primary">
        <Check className="size-3" />
        {s.currentPill}
      </Pill>
    )
  }

  return (
    <Button
      disabled={use.connectingId !== null || Boolean(use.disconnectingId)}
      onClick={() => use.onUse(connectionId, url)}
      size="sm"
      variant="outline"
    >
      {use.connectingId === connectionId ? <Loader2 className="animate-spin" /> : null}
      {t.shell.gatewayMenu.switchToMachine}
    </Button>
  )
}

/**
 * The Machines page's saved Cloud connections: rows saved by hand (a known machine URL), each
 * switchable in place or removable. The Hermes Cloud account listing that used to sit under this
 * (the gateway's Nous accounts with their machines, Start, sign-in) is deleted: Xinyuan no longer
 * signs in to a Nous account, so there is no account to list. Saved rows are plain connections
 * and stay manageable here and in the registry below.
 */
export function CloudModePanel({ activeConnectionId, connectingId, connections, onUse, pending }: CloudModePanelProps) {
  const { t } = useI18n()
  const s = t.settings.connections
  const [disconnectTarget, setDisconnectTarget] = useState<CloudDisconnectTarget | null>(null)
  const [disconnectingId, setDisconnectingId] = useState<null | string>(null)
  const canRemove = Boolean(window.hermesDesktop?.connections?.remove)

  const cloudRows = connections.filter(connection => connection.kind === 'cloud')

  const confirmDisconnect = useCallback(async () => {
    if (!disconnectTarget) {
      return
    }

    const target = disconnectTarget
    setDisconnectingId(target.connectionId)

    try {
      await disconnectSavedConnection(target.connectionId, { activeConnectionId })
    } catch (err) {
      notifyError(err, s.removeFailed)
    } finally {
      setDisconnectingId(null)
      setDisconnectTarget(null)
    }
  }, [activeConnectionId, disconnectTarget, s.removeFailed])

  const use: CloudUseMachine = {
    activeConnectionId,
    connectingId,
    disconnectingId,
    onDisconnect: canRemove ? setDisconnectTarget : undefined,
    onUse
  }

  return (
    <div className="grid gap-4" data-slot="cloud-mode-panel">
      {pending}
      {cloudRows.length > 0 && (
        <SettingsCard classicClassName="mt-5 grid gap-1" className="portal-connection-panel">
          <div className="grid gap-1">
            <div className="text-[length:var(--conversation-caption-font-size)] font-medium text-(--ui-text-secondary)">
              {s.kindCloud}
            </div>
            <p className="mb-2 text-xs text-muted-foreground">{s.kindCloudDesc}</p>
            {cloudRows.map(connection => (
              <div data-slot="saved-cloud-gateway" key={connection.id}>
                <ListRow
                  action={
                    <div className="flex flex-wrap items-center justify-end gap-2">
                      <UseMachineAction connectionId={connection.id} url={connection.url} use={use} />
                      {canRemove && (
                        <Button
                          disabled={connectingId !== null || disconnectingId !== null}
                          onClick={() =>
                            setDisconnectTarget({
                              connectionId: connection.id,
                              label: connection.label
                            })
                          }
                          size="sm"
                          variant="outline"
                        >
                          {disconnectingId === connection.id ? <Loader2 className="animate-spin" /> : null}
                          {s.removeConnection}
                        </Button>
                      )}
                    </div>
                  }
                  description={connection.url}
                  title={connection.label}
                />
              </div>
            ))}
          </div>
        </SettingsCard>
      )}
      <ConfirmDialog
        confirmLabel={s.removeConnection}
        description={disconnectTarget ? s.removeConfirmDesc(disconnectTarget.label) : ''}
        destructive
        onClose={() => setDisconnectTarget(null)}
        onConfirm={confirmDisconnect}
        open={disconnectTarget !== null}
        title={s.removeConfirmTitle}
      />
    </div>
  )
}
