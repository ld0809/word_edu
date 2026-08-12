import type { ReactNode } from 'react'
import { AppLogo } from './AppLogo'

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="auth-page">
      <section className="auth-panel">
        <AppLogo />
        {children}
      </section>
    </main>
  )
}

