import { useI18n } from '@/i18n'

import type { HostedPhase } from './types'

/** The hosted-connectors notice line. The free-tier sign-in it used to offer
 *  (a guest identity's "sign in" button) was removed in v1.0.0-xinyuan.2 with
 *  the free tier: a signed-out page no longer has a sign-in to offer, so it
 *  shows nothing, and only the unavailable line remains. */
export function HostedNotice({ phase }: { phase: HostedPhase }) {
  const { t } = useI18n()
  const copy = t.connectorsPage.page

  if (phase === 'unavailable') {
    return <p className="shrink-0 text-[0.7rem] text-(--ui-text-tertiary)">{copy.managedUnavailable}</p>
  }

  return null
}
