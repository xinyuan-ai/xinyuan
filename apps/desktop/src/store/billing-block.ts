import type { BillingBlock } from '@hermes/shared'
import { atom } from 'nanostores'

import { openExternalLink } from '@/lib/external-link'

/**
 * The active inference billing wall, if any. Set from the gateway
 * `message.complete` / `error` event when a turn fails with
 * `FailoverReason.billing`. One global slot: a credit wall on the active
 * session's provider is the whole app's problem, and the newest block wins.
 * Cleared when a new turn starts or the user dismisses.
 *
 * There is no in-app billing page anymore (the Nous account/plan/billing
 * surface was removed in v1.0.0-xinyuan.2): recovery opens the current
 * provider's own billing page when the turn named one, and otherwise does
 * nothing but dismiss.
 */
export interface ActiveBillingBlock {
  block: BillingBlock
  sessionId: string
  at: number
}

export const $billingBlock = atom<ActiveBillingBlock | null>(null)

export function setBillingBlock(sessionId: string, block: BillingBlock): void {
  $billingBlock.set({ at: Date.now(), block, sessionId })
}

export function clearBillingBlock(sessionId?: string): void {
  const current = $billingBlock.get()

  if (!current) {
    return
  }

  // A scoped clear (new turn on session X) must not wipe a block raised by a
  // different session's provider.
  if (sessionId && current.sessionId !== sessionId) {
    return
  }

  $billingBlock.set(null)
}

/**
 * The single recovery action for a billing wall, shared by the toast and the
 * in-chat banner so both behave identically: a provider that named its own
 * billing page deep-links out to it; otherwise there is nothing to open.
 */
export function runBillingRecovery(block: BillingBlock): void {
  if (block.billing_url) {
    openExternalLink(block.billing_url)
  }
}

export function billingCtaLabel(_block: BillingBlock, copy: { addCredits: string }): string {
  return copy.addCredits
}
