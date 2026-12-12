import { type BundledLocale, isBundledLocale } from '@/i18n'

/**
 * Copy the kept Hermes Cloud flows still need: the re-auth prompt for a saved Cloud
 * connection whose sign-in lapsed (`lib/cloud-signin.ts`, `lib/browser-transport.ts`) and the
 * "Waking <machine>…" notice (`lib/cloud-waking.ts`). Moved out of Settings when the
 * Cloud machines page (its Nous account listing, sign-in and start) was deleted: the page's
 * own copy is gone, but these strings belong to the retained saved-connection flows, not
 * to the deleted page. Values are verbatim from the old page copy; no wording changed here.
 */
export interface CloudSignInCopy {
  signInAgain: string
  signInNous: string
  scopeRequiredHint: string
  waking: (label: string) => string
  errors: { org_selection_required: string; portal_signin_required: string }
}

const en: CloudSignInCopy = {
  signInAgain: 'Sign in again',
  signInNous: 'Sign in to Nous',
  scopeRequiredHint: 'This sign-in predates Hermes Cloud access. Sign in to Nous again (Providers settings, or `hermes auth add nous`) to open machines from this account.',
  waking: label => `Waking ${label}… this can take up to a minute.`,
  errors: {
    org_selection_required: 'This sign-in isn’t pinned to one team. Sign in to Nous again and choose a team.',
    portal_signin_required: 'Your Nous sign-in has expired. Sign in again (Providers settings, or `hermes auth add nous`).'
  }
}

const de: CloudSignInCopy = {
  signInAgain: 'Erneut anmelden',
  signInNous: 'Bei Nous anmelden',
  scopeRequiredHint: 'Diese Anmeldung ist älter als der Xinyuan-Cloud-Zugriff. Melde dich erneut bei Nous an (Anbieter-Einstellungen oder `hermes auth add nous`), um Maschinen mit diesem Konto zu öffnen.',
  waking: label => `${label} wird aufgeweckt… das kann bis zu einer Minute dauern.`,
  errors: {
    org_selection_required: 'Diese Anmeldung ist an kein einzelnes Team gebunden. Melde dich erneut bei Nous an und wähle ein Team.',
    portal_signin_required: 'Deine Nous-Anmeldung ist abgelaufen. Melde dich erneut an (Anbieter-Einstellungen oder `hermes auth add nous`).'
  }
}

const es: CloudSignInCopy = {
  signInAgain: 'Volver a iniciar sesión',
  signInNous: 'Iniciar sesión en Nous',
  scopeRequiredHint: 'Este inicio de sesión es anterior al acceso a Hermes Cloud. Vuelve a iniciar sesión en Nous (ajustes de Proveedores o `hermes auth add nous`) para abrir máquinas con esta cuenta.',
  waking: label => `Despertando ${label}… puede tardar hasta un minuto.`,
  errors: {
    org_selection_required: 'Este inicio de sesión no está vinculado a un solo equipo. Vuelve a iniciar sesión en Nous y elige un equipo.',
    portal_signin_required: 'Tu sesión de Nous caducó. Vuelve a iniciar sesión (ajustes de Proveedores o `hermes auth add nous`).'
  }
}

const fr: CloudSignInCopy = {
  signInAgain: 'Se reconnecter',
  signInNous: 'Se connecter à Nous',
  scopeRequiredHint: 'Cette connexion est antérieure à l’accès Hermes Cloud. Reconnectez-vous à Nous (réglages Fournisseurs, ou `hermes auth add nous`) pour ouvrir des machines avec ce compte.',
  waking: label => `Réveil de ${label}… cela peut prendre jusqu’à une minute.`,
  errors: {
    org_selection_required: 'Cette connexion n’est liée à aucune équipe précise. Reconnectez-vous à Nous et choisissez une équipe.',
    portal_signin_required: 'Votre connexion à Nous a expiré. Reconnectez-vous (paramètres Fournisseurs, ou `hermes auth add nous`).'
  }
}

const ja: CloudSignInCopy = {
  signInAgain: 'もう一度サインイン',
  signInNous: 'Nous にサインイン',
  scopeRequiredHint: 'このサインインは Hermes Cloud へのアクセスより前のものです。このアカウントでマシンを開くには、Nous にもう一度サインインしてください（プロバイダー設定、または `hermes auth add nous`）。',
  waking: label => `${label} を起動しています… 最大 1 分かかることがあります。`,
  errors: {
    org_selection_required: 'このサインインは 1 つのチームに固定されていません。Nous にもう一度サインインしてチームを選んでください。',
    portal_signin_required: 'Nous のサインインの有効期限が切れました。もう一度サインインしてください（プロバイダー設定、または `hermes auth add nous`）。'
  }
}

const zh: CloudSignInCopy = {
  signInAgain: '重新登录',
  signInNous: '登录 Nous',
  scopeRequiredHint: '此登录早于 Hermes Cloud 访问权限。请重新登录 Nous（在提供商设置中，或运行 `hermes auth add nous`），以便用此账户打开机器。',
  waking: label => `正在唤醒 ${label}… 最多可能需要一分钟。`,
  errors: {
    org_selection_required: '此登录未绑定到单个团队。请重新登录 Nous 并选择一个团队。',
    portal_signin_required: '你的 Nous 登录已过期。请重新登录（“提供商”设置，或 `hermes auth add nous`）。'
  }
}

const zhHant: CloudSignInCopy = {
  signInAgain: '重新登入',
  signInNous: '登入 Nous',
  scopeRequiredHint: '此登入早於 Hermes Cloud 存取權限。請重新登入 Nous（在提供者設定中，或執行 `hermes auth add nous`），以便用此帳戶開啟機器。',
  waking: label => `正在喚醒 ${label}… 最多可能需要一分鐘。`,
  errors: {
    org_selection_required: '此登入未綁定到單一團隊。請重新登入 Nous 並選擇一個團隊。',
    portal_signin_required: '你的 Nous 登入已過期。請重新登入（「供應商」設定，或 `hermes auth add nous`）。'
  }
}

const ru: CloudSignInCopy = {
  signInAgain: 'Войти снова',
  signInNous: 'Войти в Nous',
  scopeRequiredHint: 'Этот вход сделан до появления доступа к Hermes Cloud. Войдите в Nous снова (настройки провайдеров или `hermes auth add nous`), чтобы открывать машины с этого аккаунта.',
  waking: label => `Пробуждаем ${label}… это может занять до минуты.`,
  errors: {
    org_selection_required: 'Этот вход не привязан к одной команде. Войдите в Nous заново и выберите команду.',
    portal_signin_required: 'Срок входа в Nous истёк. Войдите заново (настройки «Провайдеры» или `hermes auth add nous`).'
  }
}

const ar: CloudSignInCopy = {
  signInAgain: 'تسجيل الدخول مجددًا',
  signInNous: 'تسجيل الدخول إلى Nous',
  scopeRequiredHint: 'تسجيل الدخول هذا أقدم من صلاحية الوصول إلى Hermes Cloud. سجّل الدخول إلى Nous مجددًا (من إعدادات المزوّدين، أو `hermes auth add nous`) لفتح الأجهزة من هذا الحساب.',
  waking: label => `جارٍ إيقاظ ${label}… قد يستغرق ذلك حتى دقيقة.`,
  errors: {
    org_selection_required: 'تسجيل الدخول هذا غير مرتبط بفريق واحد. سجّل الدخول إلى Nous مجددًا واختر فريقًا.',
    portal_signin_required: 'انتهت صلاحية تسجيل دخولك إلى Nous. سجّل الدخول مجددًا (إعدادات المزوّدين، أو `hermes auth add nous`).'
  }
}

const COPY: Record<BundledLocale, CloudSignInCopy> = { en, de, es, fr, ja, zh, 'zh-hant': zhHant, ru, ar }

export function cloudSignInCopy(locale: string): CloudSignInCopy {
  return COPY[isBundledLocale(locale) ? locale : 'en']
}
