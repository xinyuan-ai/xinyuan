import { useStore } from '@nanostores/react'
import { useEffect, useMemo, useRef, useState } from 'react'

import { Progress } from '@/components/ui/progress'
import { useI18n } from '@/i18n'
import { isProviderSetupErrorMessage } from '@/lib/provider-setup-errors'
import { $desktopBoot, type DesktopBootState } from '@/store/boot'
import { $setupReadyTick } from '@/store/live-sync'
import {
  $desktopOnboarding,
  clearPendingProviderOAuth,
  confirmOnboardingModel,
  DEFAULT_MANUAL_ONBOARDING_REASON,
  DEFAULT_ONBOARDING_REASON,
  type OnboardingContext,
  peekPendingProviderOAuth,
  refreshOnboarding,
  startProviderOAuth
} from '@/store/onboarding'
import { $setupGuidePhase } from '@/store/onboarding-phase'
import { $onboardingSurfaces, onboardingSurfaceActive } from '@/store/onboarding-presence'
import { $guideRecovery, $guideSuspended } from '@/store/setup-guide'
import { $setupGuideOnboarding } from '@/store/shell-policy'
import { usePortalShell } from '@/store/shell-variant'

import { FlowPanel } from './flow'
import { SetupGuide, SetupGuideOffer } from './guide'
import { OnboardingSurface } from './surface'
import { XinyuanApiForm } from './xinyuan-form'

export {
  FeaturedProviderRow,
  FireworksProviderRow,
  KeyProviderRow,
  LocalModelsProviderRow,
  OpenRouterProviderRow,
  ProviderRow,
  providerTitle,
  sortProviders
} from './providers'

import { $gateway, activeGatewayConnectionId } from '@/store/gateway'
import { captureOnboardingScope, requestOnboardingGateway } from '@/store/onboarding-scope'

interface DesktopOnboardingOverlayProps {
  enabled: boolean
  onCompleted?: () => void
  profile: string
  requestGateway: OnboardingContext['requestGateway']
}

export interface ApiKeyOption {
  description?: string
  docsUrl: string
  envKey: string
  id: string
  name: string
  placeholder?: string
  short?: string
}

// Exit choreography, mirroring the gateway "connecting" overlay's timing:
// text-out (360ms: CONNECTED fades down, rest scrambles+fades) → hold (300ms)
// → surface-out (520ms, held back by [transition-delay:660ms]). Finalize after.
const ONBOARDING_EXIT_MS = 1180

export function DesktopOnboardingOverlay({
  enabled,
  onCompleted,
  profile,
  requestGateway
}: DesktopOnboardingOverlayProps) {
  const { t } = useI18n()
  const onboarding = useStore($desktopOnboarding)
  const boot = useStore($desktopBoot)
  useStore($onboardingSurfaces)
  const guidePhase = useStore($setupGuidePhase)
  const guideSuspended = useStore($guideSuspended)
  const guideRecovery = useStore($guideRecovery)
  const setupGuide = useStore($setupGuideOnboarding)
  const onCompletedRef = useRef(onCompleted)
  onCompletedRef.current = onCompleted
  useStore($gateway)
  const connectionId = activeGatewayConnectionId()

  const scope = useMemo(
    () => onboarding.targetScope ?? captureOnboardingScope({ connectionId, profile }),
    [onboarding.targetScope, profile, connectionId]
  )

  // Async flows retain the initiating route even after the overlay closes.
  const ctx = useMemo<OnboardingContext>(
    () => ({
      scope,
      profile: scope.profile ?? undefined,
      requestGateway:
        scope.connectionId || (scope.profile && onboarding.targetScope)
          ? (method, params) => requestOnboardingGateway(scope, method, params)
          : requestGateway,
      onCompleted: () => onCompletedRef.current?.()
    }),
    [onboarding.targetScope, scope, requestGateway]
  )

  // Cinematic exit on "Begin": dissolve the panel + overlay (revealing the chat
  // behind), THEN finalize so the unmount lands after the fade — mirrors the
  // connecting overlay's exit choreography instead of cutting instantly.
  const [leaving, setLeaving] = useState(false)

  const finalizeOnboarding = () => {
    if (leaving) {
      return
    }

    const reduce = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

    if (reduce) {
      void confirmOnboardingModel(ctx)

      return
    }

    setLeaving(true)
    window.setTimeout(() => void confirmOnboardingModel(ctx), ONBOARDING_EXIT_MS)
  }

  useEffect(() => {
    if (enabled || onboarding.requested) {
      void refreshOnboarding(ctx)
    }
  }, [ctx, enabled, onboarding.requested])

  // The boot bootstrap re-announces `setup.ready` when a background retry of
  // the free-tier set-up succeeds after a failed first attempt. A picker that
  // is up only because that set-up failed re-checks readiness and gives way
  // on its own. An untouched picker only: a manual open, a provider flow in
  // progress, or the API-key form (which leaves the flow idle while the user
  // types) is left alone, and the check is repeated after the readiness
  // round so a key form opened in the meantime survives too.
  useEffect(
    () =>
      $setupReadyTick.listen(() => {
        const untouched = () => {
          const current = $desktopOnboarding.get()

          return (
            // `!== true` rather than `=== false`: an UNRESOLVED readiness state
            // (a boot round whose probes both timed out) is left at `null`
            // instead of being written down as unconfigured, and it needs this
            // tick to settle too — otherwise the overlay sits on its
            // "starting" header with nothing left to re-check it.
            !current.manual &&
            current.configured !== true &&
            current.flow.status === 'idle' &&
            current.mode === 'oauth' &&
            !current.localEndpoint
          )
        }

        if (untouched()) {
          void refreshOnboarding(ctx, untouched)
        }
      }),
    [ctx]
  )
  // When the Providers settings page asked to connect a specific provider, the
  // store stashed its id. Once the provider list has loaded and we're back at
  // an idle picker, launch that exact OAuth flow so the user lands directly in
  // sign-in instead of the picker they just came from.
  useEffect(() => {
    if (!onboarding.manual || onboarding.providers === null || onboarding.flow.status !== 'idle') {
      return
    }

    const pendingId = peekPendingProviderOAuth()

    if (!pendingId) {
      return
    }

    const provider = onboarding.providers.find(p => p.id === pendingId)

    if (provider) {
      // Only clear once we've committed to launching it, so a failed/empty
      // provider fetch doesn't silently drop the hand-off.
      clearPendingProviderOAuth()
      void startProviderOAuth(provider, ctx)
    } else if (onboarding.providers.length > 0) {
      // The list loaded but the id isn't a real provider — drop the stale
      // hand-off. An empty list means the fetch isn't ready yet, so keep it
      // and let a later refresh retry.
      clearPendingProviderOAuth()
    }
  }, [ctx, onboarding.flow.status, onboarding.manual, onboarding.providers])

  if (setupGuide && !onboarding.manual && (guidePhase === 'shown' || guideRecovery)) {
    return guideRecovery || guideSuspended ? <SetupGuideOffer /> : <SetupGuide ctx={ctx} />
  }

  if (!onboarding.manual && onboardingSurfaceActive()) {
    return null
  }

  // Mount from frame 1 so we replace the boot overlay seamlessly. The
  // configured field stays null until the runtime check resolves; only then
  // do we know whether to dismiss (true) or surface the picker (false).
  // EXCEPTION: manual mode (user opened the selector from a working app to
  // add/switch a provider) shows the overlay regardless of configured state.
  if (onboarding.configured === true && !onboarding.manual) {
    return null
  }

  // The user chose "I'll choose a provider later" on first run. Stay out of the
  // way on every subsequent launch — they re-enter via Settings → Providers
  // (manual mode), which sets manual=true and bypasses this gate.
  // `requested` also outranks the skip: it is only ever set when the user hit a
  // REAL credential wall (the submit-time deferred warning, a stream that
  // reported a provider setup error), never by a passive readiness round. Now
  // that the skip is durable, without this a genuinely broken provider could
  // leave the user with a prompt that silently refuses to send and no picker.
  if (onboarding.firstRunSkipped && !onboarding.requested && !onboarding.manual) {
    return null
  }

  const { flow } = onboarding
  // Show the launch reason only when it's a meaningful, caller-supplied prompt —
  // suppress the generic defaults (useless noise) and provider-setup errors
  // (those are surfaced by FlowPanel, not as a banner).
  const rawReason = onboarding.reason?.trim() || null

  const reason =
    rawReason &&
    !isProviderSetupErrorMessage(rawReason) &&
    rawReason !== DEFAULT_ONBOARDING_REASON &&
    rawReason !== DEFAULT_MANUAL_ONBOARDING_REASON
      ? rawReason
      : null

  // In manual mode the app is already configured, so the flow is "ready"
  // immediately — no runtime gate needed. Otherwise wait for the readiness
  // check (configured === false) before showing the form.
  // First run (and manual re-open) goes straight to the Xinyuan API form:
  // the relay at yuangeluyou.com/v1 is the only provider this build ships,
  // and the key + model form is where it is configured.
  const ready = onboarding.manual || (enabled && onboarding.configured === false)
  const showPicker = flow.status === 'idle' || flow.status === 'success'
  // The final "you're in" screen drops the card chrome and floats centered on
  // the surface — same bare, cinematic treatment as the connecting overlay.
  const bare = ready && (!showPicker && flow.status === 'confirming_model')

  return (
    <OnboardingSurface bare={bare} leaving={leaving} manual={onboarding.manual}>
      {showPicker || !ready ? <Header page={!onboarding.manual} /> : null}
      <div className="onboarding-body grid gap-3 p-5">
        {reason ? <ReasonNotice reason={reason} /> : null}
        {ready ? (
          showPicker ? (
            <XinyuanApiForm ctx={ctx} />
          ) : (
            <FlowPanel ctx={ctx} flow={flow} leaving={leaving} onBegin={finalizeOnboarding} />
          )
        ) : (
          <Preparing boot={boot} />
        )}
      </div>
    </OnboardingSurface>
  )
}

// The launch reason is a prompt ("why am I seeing this"), not an error. Only
// rendered for meaningful caller-supplied reasons (defaults are filtered out
// upstream), so it never shows the generic "no provider configured" noise.
function ReasonNotice({ reason }: { reason: string }) {
  return (
    <div className="rounded-2xl border border-(--ui-stroke-tertiary) bg-(--ui-bg-tertiary)/40 px-4 py-3 text-sm text-muted-foreground">
      {reason}
    </div>
  )
}

function Preparing({ boot }: { boot: DesktopBootState }) {
  const { t } = useI18n()
  const progress = Math.max(2, Math.min(100, Math.round(boot.progress)))
  const hasError = Boolean(boot.error)
  const installing = boot.phase.startsWith('runtime.')

  return (
    <div className="grid gap-3" role="status">
      <p className="text-sm text-muted-foreground">
        {installing ? t.onboarding.preparingInstall : t.onboarding.starting}
      </p>
      <Progress
        aria-label={installing ? t.onboarding.preparingInstall : t.onboarding.starting}
        destructive={hasError}
        size="lg"
        value={progress / 100}
      />
      <div className="flex items-center justify-between gap-3 text-xs text-muted-foreground">
        <span className="truncate">{boot.message}</span>
        <span>{progress}%</span>
      </div>
      {hasError ? <p className="text-xs text-destructive">{boot.error}</p> : null}
    </div>
  )
}

function Header({ page }: { page: boolean }) {
  const { t } = useI18n()
  const simplified = usePortalShell()
  const Heading = simplified && page ? 'h1' : 'h2'

  return (
    <div className="onboarding-heading bg-(--ui-chat-bubble-background) px-5 pt-5 pb-1">
      <Heading className="text-[0.9375rem] font-semibold tracking-tight">{t.onboarding.headerTitle}</Heading>
      <p className="mt-1 max-w-xl text-[0.8125rem] leading-5 text-(--ui-text-tertiary)">填写 API 密钥和模型名称即可开始使用。</p>
    </div>
  )
}
