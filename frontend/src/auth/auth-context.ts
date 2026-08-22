import { createContext, useContext } from 'react'
import type { LearningStage, User } from '../api/types'

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated' | 'error'

export interface AuthContextValue {
  status: AuthStatus
  user: User | null
  refresh: () => Promise<void>
  login: (email: string, password: string) => Promise<User>
  register: (email: string, password: string, code: string) => Promise<User>
  logout: () => Promise<void>
  updateStage: (stage: LearningStage) => Promise<User>
  setCurrentTextbook: (textbookId: string) => Promise<User>
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}

