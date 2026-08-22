import type { Request } from 'express'

export type LearningStage = 'elementary' | 'middle' | 'high'

export interface AuthenticatedUser {
  id: string
  email: string
  learningStage: LearningStage | null
  currentTextbookId: string | null
}

export interface AuthenticatedRequest extends Request {
  user: AuthenticatedUser
}
