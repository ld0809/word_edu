import type {
  AdminStats,
  AuthResponse,
  CreateWordFeedbackResponse,
  LearningRecordResponse,
  LearningSession,
  LearningSessionItem,
  LearningStage,
  ListWordFeedbackResponse,
  PublicLanding,
  PublicWordDetailResponse,
  PublicWordListResponse,
  SetCurrentTextbookResponse,
  TextbookOverview,
  VerificationCodeResponse,
  WordFeedbackIssueType,
  WordFeedbackStatus,
} from './types'

interface ErrorPayload {
  code?: unknown
}

interface SessionPayload extends Omit<LearningSession, 'sessionId' | 'items'> {
  id?: string
  sessionId?: string
  items: Array<
    Omit<LearningSessionItem, 'word'> & {
      word: Omit<
        LearningSessionItem['word'],
        'definitions' | 'senses' | 'examples' | 'forms' | 'imageUrl' | 'imageAlt'
      > & {
        definitions?: string[]
        definitionZh?: string
        senses?: LearningSessionItem['word']['senses']
        examples?: LearningSessionItem['word']['examples']
        forms?: LearningSessionItem['word']['forms']
        imageUrl?: string | null
        imageAlt?: string
      }
    }
  >
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    public readonly details: Record<string, unknown> = {},
  ) {
    super(code)
    this.name = 'ApiError'
  }
}

type UnauthorizedListener = () => void
const unauthorizedListeners = new Set<UnauthorizedListener>()

export function subscribeToUnauthorized(listener: UnauthorizedListener) {
  unauthorizedListeners.add(listener)
  return () => {
    unauthorizedListeners.delete(listener)
  }
}

function notifyUnauthorized() {
  unauthorizedListeners.forEach((listener) => listener())
}

async function parseJson(response: Response): Promise<unknown> {
  const contentType = response.headers.get('content-type') ?? ''
  if (!contentType.includes('application/json')) return null

  try {
    return await response.json()
  } catch {
    return null
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, {
      ...init,
      credentials: 'include',
      headers: {
        ...(init.body ? { 'Content-Type': 'application/json' } : {}),
        ...init.headers,
      },
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR')
  }

  const payload = await parseJson(response)
  if (!response.ok) {
    const errorPayload = payload as ErrorPayload | null
    const code =
      typeof errorPayload?.code === 'string'
        ? errorPayload.code
        : response.status === 401
          ? 'UNAUTHORIZED'
          : 'REQUEST_FAILED'
    if (response.status === 401) notifyUnauthorized()
    throw new ApiError(
      response.status,
      code,
      (payload as Record<string, unknown> | null) ?? {},
    )
  }

  return payload as T
}

function normalizeSession(payload: SessionPayload): LearningSession {
  return {
    sessionId: payload.sessionId ?? payload.id ?? '',
    currentIndex: payload.currentIndex,
    reviewCount: payload.reviewCount,
    newCount: payload.newCount,
    items: payload.items.map((item) => ({
      ...item,
      word: {
        ...item.word,
        definitions:
          item.word.definitions ??
          (item.word.definitionZh ? [item.word.definitionZh] : []),
        senses: item.word.senses ?? [],
        examples: item.word.examples ?? [],
        forms: item.word.forms ?? [],
        imageUrl:
          item.word.imageUrl?.trim() || '/images/word-illustration.svg',
        imageAlt:
          item.word.imageAlt?.trim() || `学习单词 ${item.word.lemma} 的插图`,
      },
    })),
  }
}

export const api = {
  async getCurrentUser() {
    return request<AuthResponse>('/api/auth/me')
  },

  async requestVerificationCode(email: string) {
    return request<VerificationCodeResponse>('/api/auth/verification-codes', {
      method: 'POST',
      body: JSON.stringify({ email }),
    })
  },

  async register(email: string, password: string, code: string) {
    return request<AuthResponse>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, verificationCode: code }),
    })
  },

  async login(email: string, password: string) {
    return request<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },

  async logout() {
    return request<void>('/api/auth/logout', { method: 'POST' })
  },

  async updateLearningStage(stage: LearningStage) {
    return request<AuthResponse>('/api/users/me/stage', {
      method: 'PATCH',
      body: JSON.stringify({ stage }),
    })
  },

  async getLearningSession() {
    const payload = await request<SessionPayload>('/api/learning/session')
    return normalizeSession(payload)
  },

  async getTextbookOverview() {
    return request<TextbookOverview>('/api/learning/textbooks')
  },

  async setCurrentTextbook(textbookId: string) {
    return request<SetCurrentTextbookResponse>('/api/learning/textbooks/current', {
      method: 'PATCH',
      body: JSON.stringify({ textbookId }),
    })
  },

  async reportSelfTestToggled(wordId: string, enabled: boolean) {
    return request<{ recorded: boolean }>('/api/events', {
      method: 'POST',
      body: JSON.stringify({ type: 'self_test_toggled', wordId, data: { enabled } }),
    })
  },

  async getPublicLanding() {
    return request<PublicLanding>('/api/public/landing')
  },

  async listPublicWords(params: {
    textbookId?: string
    letter?: string
    q?: string
    page?: number
    pageSize?: number
  } = {}) {
    const search = new URLSearchParams()
    if (params.textbookId) search.set('textbookId', params.textbookId)
    if (params.letter) search.set('letter', params.letter)
    if (params.q) search.set('q', params.q)
    if (params.page) search.set('page', String(params.page))
    if (params.pageSize) search.set('pageSize', String(params.pageSize))
    const query = search.toString()
    return request<PublicWordListResponse>(`/api/public/words${query ? `?${query}` : ''}`)
  },

  async getPublicWord(wordId: string) {
    return request<PublicWordDetailResponse>(`/api/public/words/${encodeURIComponent(wordId)}`)
  },

  async getAdminStats(adminToken?: string) {
    const headers: Record<string, string> = {}
    if (adminToken) headers['x-admin-token'] = adminToken
    return request<AdminStats>('/api/admin/stats', { headers })
  },

  async recordLearning(sessionId: string, wordId: string) {
    return request<LearningRecordResponse>('/api/learning/records', {
      method: 'POST',
      body: JSON.stringify({ sessionId, wordId }),
    })
  },

  async createWordFeedback(input: {
    wordId: string
    sessionId?: string | null
    items: Array<{ issueType: WordFeedbackIssueType; note?: string | null }>
  }) {
    return request<CreateWordFeedbackResponse>('/api/learning/feedback', {
      method: 'POST',
      body: JSON.stringify(input),
    })
  },

  async listWordFeedback(params: {
    issueType?: WordFeedbackIssueType
    status?: WordFeedbackStatus
    wordId?: string
  } = {}) {
    const search = new URLSearchParams()
    if (params.issueType) search.set('issueType', params.issueType)
    if (params.status) search.set('status', params.status)
    if (params.wordId) search.set('wordId', params.wordId)
    const query = search.toString()
    return request<ListWordFeedbackResponse>(
      `/api/learning/feedback${query ? `?${query}` : ''}`,
    )
  },
}

const safeMessages: Record<string, string> = {
  EMAIL_ALREADY_REGISTERED: '该邮箱已注册，请直接登录。',
  INVALID_CREDENTIALS: '邮箱或密码错误。',
  INVALID_VERIFICATION_CODE: '验证码不正确，请重新输入。',
  VERIFICATION_CODE_INVALID: '验证码不正确，请重新输入。',
  VERIFICATION_CODE_EXPIRED: '验证码已过期，请重新发送。',
  VERIFICATION_CODE_ATTEMPTS_EXCEEDED: '验证码尝试次数过多，请重新发送。',
  VERIFICATION_CODE_RATE_LIMITED: '验证码操作过于频繁，请稍后再试。',
  PASSWORD_REQUIREMENTS_NOT_MET: '密码至少 8 位，且需同时包含字母和数字。',
  AUTH_RATE_LIMITED: '操作过于频繁，请稍后再试。',
  LOGIN_RATE_LIMITED: '登录尝试次数过多，请稍后再试。',
  LOGIN_EMAIL_RATE_LIMITED: '该邮箱登录尝试次数过多，请稍后再试。',
  LOGIN_IP_RATE_LIMITED: '当前网络登录尝试次数过多，请稍后再试。',
  VERIFICATION_EMAIL_RATE_LIMITED: '该邮箱验证码发送过于频繁，请稍后再试。',
  VERIFICATION_IP_RATE_LIMITED: '当前网络验证码发送过于频繁，请稍后再试。',
  TOO_MANY_REQUESTS: '操作过于频繁，请稍后再试。',
  STAGE_NOT_SUPPORTED: '当前仅支持高中阶段学习。',
  NETWORK_ERROR: '网络连接失败，请检查网络后重试。',
  UNAUTHORIZED: '登录状态已失效，请重新登录。',
  AUTHENTICATION_REQUIRED: '登录状态已失效，请重新登录。',
  SESSION_INVALID: '本次学习已失效，请重新加载。',
  WORD_NOT_FOUND: '词库中不存在该单词。',
  FEEDBACK_ITEMS_REQUIRED: '请至少选择一个问题类型。',
  TEXTBOOK_NOT_FOUND: '教材不存在或已下线。',
  NO_WORDS_AVAILABLE: '当前没有到期复习词或未学新词。',
  ADMIN_TOKEN_INVALID: '管理令牌无效。',
  ADMIN_TOKEN_NOT_CONFIGURED: '生产环境需配置 ADMIN_TOKEN 才能访问看板。',
}

export function getSafeErrorMessage(error: unknown, fallback: string) {
  if (error instanceof ApiError) return safeMessages[error.code] ?? fallback
  return fallback
}
