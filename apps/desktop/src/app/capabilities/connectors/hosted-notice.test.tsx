import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { HostedNotice } from './hosted-notice'

afterEach(() => {
  cleanup()
})

describe('the Connectors notice line', () => {
  it('offers no sign-in when the page is ready (the free tier is gone)', () => {
    const { container } = render(<HostedNotice phase="ready" />)

    expect(container.firstChild).toBeNull()
    expect(screen.queryByRole('button', { name: 'Sign in' })).toBeNull()
  })

  it('shows the unavailable line when managed apps are unavailable', () => {
    render(<HostedNotice phase="unavailable" />)

    expect(screen.getByText('Managed apps are not available for this account yet.')).toBeTruthy()
  })
})
