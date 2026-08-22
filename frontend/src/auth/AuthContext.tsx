import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { ApiError, api, subscribeToUnauthorized } from '../api/client'
import type { User } from '../api/types'
import { AuthContext, type AuthContextValue, type AuthStatus } from './auth-context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [user, setUser] = useState<User | null>(null)

  const refresh = useCallback(async () => {
    setStatus('loading')
    try {
      const response = await api.getCurrentUser()
      setUser(response.user)
      setStatus('authenticated')
    } catch (error) {
      setUser(null)
      setStatus(
        error instanceof ApiError && error.status === 401
          ? 'unauthenticated'
          : 'error',
      )
    }
  }, [])

  useEffect(
    () =>
      subscribeToUnauthorized(() => {
        setUser(null)
        setStatus('unauthenticated')
      }),
    [],
  )

  useEffect(() => {
    let active = true
    void api
      .getCurrentUser()
      .then((response) => {
        if (!active) return
        setUser(response.user)
        setStatus('authenticated')
      })
      .catch((error: unknown) => {
        if (!active) return
        setUser(null)
        setStatus(
          error instanceof ApiError && error.status === 401
            ? 'unauthenticated'
            : 'error',
        )
      })
    return () => {
      active = false
    }
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      refresh,
      async login(email, password) {
        const response = await api.login(email, password)
        setUser(response.user)
        setStatus('authenticated')
        return response.user
      },
      async register(email, password, code) {
        const response = await api.register(email, password, code)
        setUser(response.user)
        setStatus('authenticated')
        return response.user
      },
      async logout() {
        await api.logout()
        setUser(null)
        setStatus('unauthenticated')
      },
      async updateStage(stage) {
        const response = await api.updateLearningStage(stage)
        setUser(response.user)
        return response.user
      },
      async setCurrentTextbook(textbookId) {
        const response = await api.setCurrentTextbook(textbookId)
        setUser(response.user)
        return response.user
      },
    }),
    [refresh, status, user],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
