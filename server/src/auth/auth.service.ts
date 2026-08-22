import { createHash, randomInt, randomUUID } from 'node:crypto'
import { HttpException, HttpStatus, Inject, Injectable } from '@nestjs/common'
import bcrypt from 'bcryptjs'
import { AnalyticsService } from '../analytics/analytics.service.js'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'
import { DatabaseService } from '../database/database.service.js'
import { throwThrottleError } from './api-throttle.exception.js'
import {
  LOGIN_FAILURE_EMAIL_LIMIT,
  LOGIN_FAILURE_IP_LIMIT,
  LOGIN_FAILURE_WINDOW_SECONDS,
  SESSION_COOKIE_NAME,
  SESSION_TTL_SECONDS,
  VERIFICATION_CODE_MAX_ATTEMPTS,
  VERIFICATION_CODE_RESEND_SECONDS,
  VERIFICATION_CODE_TTL_SECONDS,
  VERIFICATION_EMAIL_WINDOW_LIMIT,
  VERIFICATION_EMAIL_WINDOW_SECONDS,
  VERIFICATION_IP_WINDOW_LIMIT,
  VERIFICATION_IP_WINDOW_SECONDS,
} from './auth.constants.js'
import type { AuthenticatedUser, LearningStage } from './auth.types.js'

interface UserRow {
  id: string
  email: string
  password_hash: string
  learning_stage: LearningStage | null
  current_textbook_id: string | null
}

interface VerificationCodeRow {
  id: string
  code_hash: string
  expires_at: string
  consumed_at: string | null
  attempt_count: number
  max_attempts: number
}

interface VerificationError {
  status: HttpStatus
  code: string
  message: string
  details?: Record<string, unknown>
}

interface ThrottleState {
  count: number
  retryAfterSeconds: number
}

export interface SessionCookieMetadata {
  name: typeof SESSION_COOKIE_NAME
  value: string
  expiresAt: string
  options: {
    httpOnly: true
    sameSite: 'lax'
    secure: boolean
    maxAge: number
    path: '/'
  }
}

export interface AuthenticationResult {
  user: AuthenticatedUser
  sessionCookie: SessionCookieMetadata
}

@Injectable()
export class AuthService {
  constructor(
    @Inject(DatabaseService) private readonly databases: DatabaseService,
    @Inject(APP_OPTIONS) private readonly options: AppOptions,
    @Inject(AnalyticsService) private readonly analytics: AnalyticsService,
  ) {}

  async requestVerificationCode(rawEmail: string, clientIp: string) {
    const email = normalizeEmail(rawEmail)
    const now = this.options.now()
    this.pruneThrottleEvents(now)
    this.assertVerificationCodeResendAllowed(email, now)
    this.assertThrottleWindow(
      'verification_email',
      email,
      VERIFICATION_EMAIL_WINDOW_LIMIT,
      now,
      'VERIFICATION_EMAIL_RATE_LIMITED',
      '该邮箱获取验证码过于频繁',
    )
    this.assertThrottleWindow(
      'verification_ip',
      clientIp,
      VERIFICATION_IP_WINDOW_LIMIT,
      now,
      'VERIFICATION_IP_RATE_LIMITED',
      '当前网络获取验证码过于频繁',
    )

    if (this.options.nodeEnv === 'production' && !this.options.verificationCodeSender) {
      throwApiError(
        HttpStatus.SERVICE_UNAVAILABLE,
        'VERIFICATION_DELIVERY_NOT_CONFIGURED',
        '验证码邮件服务未配置',
      )
    }

    const code = randomInt(0, 1_000_000).toString().padStart(6, '0')
    const requestId = randomUUID()
    const requestedAt = now.toISOString()
    const expiresAt = new Date(now.getTime() + VERIFICATION_CODE_TTL_SECONDS * 1_000).toISOString()
    const reserveRequest = this.databases.learning.transaction(() => {
      this.databases.learning
        .prepare(
          `INSERT INTO verification_codes
            (id, email, purpose, code_hash, requested_at, expires_at, max_attempts)
           VALUES (?, ?, 'register', ?, ?, ?, ?)`,
        )
        .run(
          requestId,
          email,
          hashVerificationCode(email, code),
          requestedAt,
          expiresAt,
          VERIFICATION_CODE_MAX_ATTEMPTS,
        )
      this.insertThrottleEvent(
        requestId,
        'verification_email',
        email,
        now,
        VERIFICATION_EMAIL_WINDOW_SECONDS,
      )
      this.insertThrottleEvent(
        requestId,
        'verification_ip',
        clientIp,
        now,
        VERIFICATION_IP_WINDOW_SECONDS,
      )
    })
    reserveRequest.immediate()

    // 开发环境不真正发送邮件：验证码通过响应中的 developmentCode 直接回显到注册界面。
    if (this.options.nodeEnv !== 'development') {
      try {
        await this.options.verificationCodeSender?.(email, code)
      } catch {
        const rollbackDelivery = this.databases.learning.transaction(() => {
          this.databases.learning.prepare('DELETE FROM auth_throttle_events WHERE request_id = ?').run(requestId)
          this.databases.learning.prepare('DELETE FROM verification_codes WHERE id = ?').run(requestId)
        })
        rollbackDelivery.immediate()
        throwApiError(HttpStatus.BAD_GATEWAY, 'VERIFICATION_DELIVERY_FAILED', '验证码发送失败')
      }
    }

    return {
      expiresInSeconds: VERIFICATION_CODE_TTL_SECONDS,
      resendAfterSeconds: VERIFICATION_CODE_RESEND_SECONDS,
      ...(this.options.nodeEnv === 'development' ? { developmentCode: code } : {}),
    }
  }

  async register(rawEmail: string, password: string, verificationCode: string): Promise<AuthenticationResult> {
    const email = normalizeEmail(rawEmail)
    validatePassword(password)
    const passwordHash = await bcrypt.hash(password, 10)
    const now = this.options.now()
    const nowIso = now.toISOString()
    const userId = randomUUID()
    const sessionCookie = this.createSessionCookieMetadata(now)

    const registerTransaction = this.databases.learning.transaction(():
      | { auth: AuthenticationResult; error?: never }
      | { error: VerificationError; auth?: never } => {
      const existing = this.databases.learning.prepare('SELECT id FROM users WHERE email = ?').get(email)
      if (existing) {
        return {
          error: { status: HttpStatus.CONFLICT, code: 'EMAIL_ALREADY_REGISTERED', message: '该邮箱已注册' },
        }
      }

      const code = this.databases.learning
        .prepare(
          `SELECT id, code_hash, expires_at, consumed_at, attempt_count, max_attempts
           FROM verification_codes
           WHERE email = ? AND purpose = 'register'
           ORDER BY requested_at DESC
           LIMIT 1`,
        )
        .get(email) as VerificationCodeRow | undefined
      const verificationError = this.consumeVerificationCode(email, verificationCode, code, nowIso)
      if (verificationError) {
        return { error: verificationError }
      }

      this.databases.learning
        .prepare(
          `INSERT INTO users (id, email, password_hash, learning_stage, created_at, updated_at)
           VALUES (?, ?, ?, NULL, ?, ?)`,
        )
        .run(userId, email, passwordHash, nowIso, nowIso)
      this.insertSession(userId, sessionCookie, nowIso)
      return { auth: { user: this.findUserById(userId), sessionCookie } }
    })

    const result = (() => {
      try {
        return registerTransaction.immediate()
      } catch {
        throwApiError(
          HttpStatus.INTERNAL_SERVER_ERROR,
          'REGISTRATION_TRANSACTION_FAILED',
          '注册事务未完成，请重试',
        )
      }
    })()
    if (result.error) {
      throwApiError(result.error.status, result.error.code, result.error.message, result.error.details)
    }
    this.analytics.track('register', result.auth.user.id, {})
    return result.auth
  }

  async login(rawEmail: string, password: string, clientIp: string): Promise<AuthenticationResult> {
    const email = normalizeEmail(rawEmail)
    const now = this.options.now()
    const requestId = randomUUID()
    this.reserveLoginAttempt(requestId, email, clientIp, now)

    const user = this.databases.learning
      .prepare('SELECT id, email, password_hash, learning_stage, current_textbook_id FROM users WHERE email = ?')
      .get(email) as UserRow | undefined
    let passwordMatches: boolean
    try {
      passwordMatches = user ? await bcrypt.compare(password, user.password_hash) : false
    } catch (error) {
      this.databases.learning.prepare('DELETE FROM auth_throttle_events WHERE request_id = ?').run(requestId)
      throw error
    }

    if (!user || !passwordMatches) {
      const emailState = this.getThrottleState('login_failure_email', email, now)
      if (emailState.count >= LOGIN_FAILURE_EMAIL_LIMIT) {
        throwThrottleError(
          'LOGIN_EMAIL_RATE_LIMITED',
          '该账号登录失败次数过多，请稍后再试',
          emailState.retryAfterSeconds,
        )
      }
      const ipState = this.getThrottleState('login_failure_ip', clientIp, now)
      if (ipState.count >= LOGIN_FAILURE_IP_LIMIT) {
        throwThrottleError(
          'LOGIN_IP_RATE_LIMITED',
          '当前网络登录失败次数过多，请稍后再试',
          ipState.retryAfterSeconds,
        )
      }
      throwApiError(HttpStatus.UNAUTHORIZED, 'INVALID_CREDENTIALS', '邮箱或密码错误')
    }

    const sessionCookie = this.createSessionCookieMetadata(now)
    const finishLogin = this.databases.learning.transaction(() => {
      this.insertSession(user.id, sessionCookie, now.toISOString())
      this.databases.learning
        .prepare("DELETE FROM auth_throttle_events WHERE action = 'login_failure_email' AND subject = ?")
        .run(email)
      this.databases.learning.prepare('DELETE FROM auth_throttle_events WHERE request_id = ?').run(requestId)
    })
    finishLogin.immediate()
    this.analytics.track('login', user.id, {})
    return { user: mapUser(user), sessionCookie }
  }

  authenticate(token: string | undefined): AuthenticatedUser {
    if (!token) {
      throwApiError(HttpStatus.UNAUTHORIZED, 'AUTHENTICATION_REQUIRED', '请先登录')
    }
    const now = this.options.now().toISOString()
    const user = this.databases.learning
      .prepare(
        `SELECT u.id, u.email, u.password_hash, u.learning_stage, u.current_textbook_id
         FROM sessions s
         JOIN users u ON u.id = s.user_id
         WHERE s.token_hash = ?
           AND s.invalidated_at IS NULL
           AND s.expires_at > ?`,
      )
      .get(hashSessionToken(token), now) as UserRow | undefined
    if (!user) {
      throwApiError(HttpStatus.UNAUTHORIZED, 'SESSION_INVALID', '登录状态已失效')
    }
    this.databases.learning
      .prepare('UPDATE sessions SET last_seen_at = ? WHERE token_hash = ?')
      .run(now, hashSessionToken(token))
    return mapUser(user)
  }

  logout(token: string | undefined) {
    if (token) {
      this.databases.learning
        .prepare('UPDATE sessions SET invalidated_at = ? WHERE token_hash = ? AND invalidated_at IS NULL')
        .run(this.options.now().toISOString(), hashSessionToken(token))
    }
    return {
      name: SESSION_COOKIE_NAME,
      options: {
        httpOnly: true as const,
        sameSite: 'lax' as const,
        secure: this.options.nodeEnv === 'production',
        path: '/' as const,
      },
    }
  }

  private reserveLoginAttempt(requestId: string, email: string, clientIp: string, now: Date) {
    const reserve = this.databases.learning.transaction(() => {
      this.pruneThrottleEvents(now)
      const emailState = this.getThrottleState('login_failure_email', email, now)
      if (emailState.count >= LOGIN_FAILURE_EMAIL_LIMIT) {
        return { dimension: 'email' as const, state: emailState }
      }
      const ipState = this.getThrottleState('login_failure_ip', clientIp, now)
      if (ipState.count >= LOGIN_FAILURE_IP_LIMIT) {
        return { dimension: 'ip' as const, state: ipState }
      }
      this.insertThrottleEvent(requestId, 'login_failure_email', email, now, LOGIN_FAILURE_WINDOW_SECONDS)
      this.insertThrottleEvent(requestId, 'login_failure_ip', clientIp, now, LOGIN_FAILURE_WINDOW_SECONDS)
      return undefined
    })
    const limited = reserve.immediate()
    if (limited) {
      throwThrottleError(
        limited.dimension === 'email' ? 'LOGIN_EMAIL_RATE_LIMITED' : 'LOGIN_IP_RATE_LIMITED',
        limited.dimension === 'email'
          ? '该账号登录失败次数过多，请稍后再试'
          : '当前网络登录失败次数过多，请稍后再试',
        limited.state.retryAfterSeconds,
      )
    }
  }

  private assertVerificationCodeResendAllowed(email: string, now: Date) {
    const latest = this.databases.learning
      .prepare(
        `SELECT requested_at
         FROM verification_codes
         WHERE email = ? AND purpose = 'register'
         ORDER BY requested_at DESC
         LIMIT 1`,
      )
      .get(email) as { requested_at: string } | undefined
    if (!latest) {
      return
    }
    const secondsSinceRequest = Math.floor((now.getTime() - Date.parse(latest.requested_at)) / 1_000)
    if (secondsSinceRequest < VERIFICATION_CODE_RESEND_SECONDS) {
      throwThrottleError(
        'VERIFICATION_CODE_RATE_LIMITED',
        '请稍后再获取验证码',
        VERIFICATION_CODE_RESEND_SECONDS - Math.max(secondsSinceRequest, 0),
      )
    }
  }

  private assertThrottleWindow(
    action: string,
    subject: string,
    limit: number,
    now: Date,
    code: string,
    message: string,
  ) {
    const state = this.getThrottleState(action, subject, now)
    if (state.count >= limit) {
      throwThrottleError(code, message, state.retryAfterSeconds)
    }
  }

  private getThrottleState(action: string, subject: string, now: Date): ThrottleState {
    const row = this.databases.learning
      .prepare(
        `SELECT COUNT(*) AS count, MIN(expires_at) AS retry_at
         FROM auth_throttle_events
         WHERE action = ? AND subject = ? AND expires_at > ?`,
      )
      .get(action, subject, now.toISOString()) as { count: number; retry_at: string | null }
    return {
      count: row.count,
      retryAfterSeconds: row.retry_at
        ? Math.max(1, Math.ceil((Date.parse(row.retry_at) - now.getTime()) / 1_000))
        : 1,
    }
  }

  private insertThrottleEvent(requestId: string, action: string, subject: string, now: Date, ttlSeconds: number) {
    this.databases.learning
      .prepare(
        `INSERT INTO auth_throttle_events (id, request_id, action, subject, occurred_at, expires_at)
         VALUES (?, ?, ?, ?, ?, ?)`,
      )
      .run(
        randomUUID(),
        requestId,
        action,
        subject,
        now.toISOString(),
        new Date(now.getTime() + ttlSeconds * 1_000).toISOString(),
      )
  }

  private pruneThrottleEvents(now: Date) {
    this.databases.learning.prepare('DELETE FROM auth_throttle_events WHERE expires_at <= ?').run(now.toISOString())
  }

  private createSessionCookieMetadata(now: Date): SessionCookieMetadata {
    const token = this.options.sessionTokenFactory()
    if (!token) {
      throw new Error('Session token factory returned an empty token')
    }
    return {
      name: SESSION_COOKIE_NAME,
      value: token,
      expiresAt: new Date(now.getTime() + SESSION_TTL_SECONDS * 1_000).toISOString(),
      options: {
        httpOnly: true,
        sameSite: 'lax',
        secure: this.options.nodeEnv === 'production',
        maxAge: SESSION_TTL_SECONDS * 1_000,
        path: '/',
      },
    }
  }

  private insertSession(userId: string, cookie: SessionCookieMetadata, now: string) {
    this.databases.learning
      .prepare(
        `INSERT INTO sessions (id, user_id, token_hash, created_at, expires_at, last_seen_at)
         VALUES (?, ?, ?, ?, ?, ?)`,
      )
      .run(randomUUID(), userId, hashSessionToken(cookie.value), now, cookie.expiresAt, now)
  }

  private consumeVerificationCode(
    email: string,
    submittedCode: string,
    code: VerificationCodeRow | undefined,
    now: string,
  ): VerificationError | undefined {
    if (!code || code.consumed_at) {
      return { status: HttpStatus.BAD_REQUEST, code: 'VERIFICATION_CODE_INVALID', message: '验证码无效' }
    }
    if (code.expires_at <= now) {
      return { status: HttpStatus.BAD_REQUEST, code: 'VERIFICATION_CODE_EXPIRED', message: '验证码已过期' }
    }
    if (code.attempt_count >= code.max_attempts) {
      return {
        status: HttpStatus.BAD_REQUEST,
        code: 'VERIFICATION_CODE_ATTEMPTS_EXCEEDED',
        message: '验证码尝试次数已达上限',
        details: { attemptsRemaining: 0 },
      }
    }
    if (code.code_hash !== hashVerificationCode(email, submittedCode)) {
      const attempts = code.attempt_count + 1
      this.databases.learning
        .prepare('UPDATE verification_codes SET attempt_count = ? WHERE id = ?')
        .run(attempts, code.id)
      return {
        status: HttpStatus.BAD_REQUEST,
        code: attempts >= code.max_attempts ? 'VERIFICATION_CODE_ATTEMPTS_EXCEEDED' : 'VERIFICATION_CODE_INVALID',
        message: attempts >= code.max_attempts ? '验证码尝试次数已达上限' : '验证码错误',
        details: { attemptsRemaining: Math.max(code.max_attempts - attempts, 0) },
      }
    }
    this.databases.learning.prepare('UPDATE verification_codes SET consumed_at = ? WHERE id = ?').run(now, code.id)
    return undefined
  }

  private findUserById(userId: string): AuthenticatedUser {
    const row = this.databases.learning
      .prepare('SELECT id, email, password_hash, learning_stage, current_textbook_id FROM users WHERE id = ?')
      .get(userId) as UserRow
    return mapUser(row)
  }
}

export function normalizeEmail(email: string) {
  return email.trim().toLowerCase()
}

function validatePassword(password: string) {
  if (!/^(?=.*[A-Za-z])(?=.*\d).{8,128}$/.test(password)) {
    throwApiError(
      HttpStatus.BAD_REQUEST,
      'PASSWORD_REQUIREMENTS_NOT_MET',
      '密码需为 8-128 位，且同时包含字母和数字',
    )
  }
}

function hashVerificationCode(email: string, code: string) {
  return createHash('sha256').update(`${email}:${code}`).digest('hex')
}

export function hashSessionToken(token: string) {
  return createHash('sha256').update(token).digest('hex')
}

function mapUser(row: UserRow): AuthenticatedUser {
  return {
    id: row.id,
    email: row.email,
    learningStage: row.learning_stage,
    currentTextbookId: row.current_textbook_id ?? null,
  }
}

export function throwApiError(
  status: HttpStatus,
  code: string,
  message: string,
  details: Record<string, unknown> = {},
): never {
  throw new HttpException({ code, message, ...details }, status)
}
