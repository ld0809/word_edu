import { resolve } from 'node:path'
import { randomBytes } from 'node:crypto'

export type VerificationCodeSender = (email: string, code: string) => Promise<void>

export interface AppOptions {
  learningDbPath: string
  vocabularyDbPath: string
  /** Which textbook's words the learning session draws from (multi-book DB guard). */
  vocabularyTextbookId: string
  workspaceRoot: string
  audioRoot: string
  nodeEnv: string
  now: () => Date
  random: () => number
  sessionTokenFactory: () => string
  verificationCodeSender?: VerificationCodeSender
}

export type AppOptionsInput = Partial<AppOptions>

export const APP_OPTIONS = Symbol('APP_OPTIONS')

export function resolveAppOptions(input: AppOptionsInput = {}): AppOptions {
  const workspaceRoot = resolve(input.workspaceRoot ?? process.cwd())
  const defaultAudioRoot = resolve(workspaceRoot, 'data/audio')
  return {
    learningDbPath: resolve(input.learningDbPath ?? process.env.LEARNING_DB_PATH ?? 'db/learning_app.sqlite'),
    vocabularyDbPath: resolve(
      input.vocabularyDbPath ?? process.env.VOCABULARY_DB_PATH ?? 'db/pep_senior_high_english.sqlite',
    ),
    vocabularyTextbookId: input.vocabularyTextbookId ?? process.env.VOCABULARY_TEXTBOOK_ID ?? 'pep-2019-b1',
    workspaceRoot,
    audioRoot: resolve(input.audioRoot ?? process.env.AUDIO_ROOT ?? defaultAudioRoot),
    nodeEnv: input.nodeEnv ?? process.env.NODE_ENV ?? 'development',
    now: input.now ?? (() => new Date()),
    random: input.random ?? Math.random,
    sessionTokenFactory: input.sessionTokenFactory ?? (() => randomBytes(32).toString('base64url')),
    verificationCodeSender: input.verificationCodeSender,
  }
}
