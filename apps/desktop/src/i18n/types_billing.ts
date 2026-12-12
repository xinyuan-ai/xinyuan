// In-thread billing notices: generic out-of-credits copy only. The Nous
// account/plan/billing surface was removed (v1.0.0-xinyuan.2): there is no
// Nous billing page to open, so titleNous/openBilling are gone.
export interface BillingTranslations {
  billingBlock: {
    titleProvider: (provider: string) => string
    fallbackMessage: string
    addCredits: string
    dismiss: string
  }
}
