// @vitest-environment node

import { mkdtempSync, mkdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { INestApplication } from '@nestjs/common'
import { Test } from '@nestjs/testing'
import Database from 'better-sqlite3'
import request from 'supertest'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { AppOptionsInput } from '../src/app-options.js'
import { AppModule } from '../src/app.module.js'
import { configureApp } from '../src/configure-app.js'

describe('learning API', () => {
  let app: INestApplication
  let workspace: string
  let learningDbPath: string
  let vocabularyDbPath: string
  let currentTime: Date

  beforeEach(async () => {
    workspace = mkdtempSync(join(tmpdir(), 'learning-api-'))
    learningDbPath = join(workspace, 'learning.sqlite')
    vocabularyDbPath = join(workspace, 'vocabulary.sqlite')
    currentTime = new Date('2026-08-09T08:00:00.000Z')
    createVocabularyFixture(vocabularyDbPath, workspace)

    const moduleRef = await Test.createTestingModule({
      imports: [
        AppModule.register({
          learningDbPath,
          vocabularyDbPath,
          workspaceRoot: workspace,
          nodeEnv: 'development',
          now: () => new Date(currentTime),
          random: () => 0,
        }),
      ],
    }).compile()

    app = moduleRef.createNestApplication()
    configureApp(app, {})
    await app.init()
  })

  afterEach(async () => {
    await app.close()
    rmSync(workspace, { recursive: true, force: true })
  })

  it('registers, selects high school, resumes a session, records idempotently, and logs out', async () => {
    const agent = request.agent(app.getHttpServer())
    const verification = await agent
      .post('/api/auth/verification-codes')
      .send({ email: ' Student@Example.COM ' })
      .expect(201)

    expect(verification.body).toMatchObject({
      expiresInSeconds: 600,
      resendAfterSeconds: 60,
    })
    expect(verification.body.developmentCode).toMatch(/^\d{6}$/)

    const registration = await agent
      .post('/api/auth/register')
      .send({
        email: ' Student@Example.COM ',
        password: 'student123',
        verificationCode: verification.body.developmentCode,
      })
      .expect(201)

    expect(registration.body.user).toMatchObject({
      email: 'student@example.com',
      learningStage: null,
    })
    expect(registration.headers['set-cookie']?.[0]).toContain('HttpOnly')
    expect(registration.headers['set-cookie']?.[0]).toContain('SameSite=Lax')
    const rawSessionToken = registration.headers['set-cookie'][0]
      .split(';')[0]
      .split('=')[1]

    await agent.get('/api/auth/me').expect(200, registration.body)

    // 'middle' is now a supported stage (PEP 2024 middle school vocabulary)
    const middleStage = await agent
      .patch('/api/users/me/stage')
      .send({ stage: 'middle' })
      .expect(200)
    expect(middleStage.body.user.learningStage).toBe('middle')

    // An invalid stage value is rejected by the DTO validation pipe
    await agent
      .patch('/api/users/me/stage')
      .send({ stage: 'kindergarten' })
      .expect(400)

    const stage = await agent.patch('/api/users/me/stage').send({ stage: 'high' }).expect(200)
    expect(stage.body.user.learningStage).toBe('high')

    const firstSession = await agent.get('/api/learning/session').expect(200)
    expect(firstSession.body).toMatchObject({
      currentIndex: 0,
      reviewCount: 0,
      newCount: 10,
    })
    expect(firstSession.body.items).toHaveLength(10)
    expect(firstSession.body.items.every((item: { type: string }) => item.type === 'new')).toBe(true)
    expect(firstSession.body.items.every((item: { word: { unit: { id: string } } }) => item.word.unit.id === 'unit-a')).toBe(true)
    expect(firstSession.body.items[0].word).toMatchObject({
      lemma: 'word-1',
      ipa: '/word-1/',
      definitions: ['n. 含义 1'],
      senses: [{ id: 1, partOfSpeech: 'n.', definitionZh: '含义 1' }],
      examples: [],
      forms: [],
      imageUrl: '/images/ai-words/word-1.png',
      imageAlt: '学习单词 word-1 的助记图',
      lastLearnedAt: null,
      formExamples: [],
      relatedWords: [],
    })
    // aid 词有 morphology 与词形例句 -> 返回非空
    const aidItem = firstSession.body.items.find(
      (item: { word: { lemma: string } }) => item.word.lemma === 'aid',
    )
    if (aidItem) {
      expect(aidItem.word.formExamples).toEqual([
        expect.objectContaining({
          form: 'aided',
          formType: 'past_tense',
          sentence: 'He aided the rescue effort.',
          translationZh: '他帮助了救援工作。',
        }),
      ])
      expect(aidItem.word.morphology).not.toBeNull()
    }
    expect(firstSession.body.items[0].word.audioUrl).toContain('/api/audio/')

    const resumed = await agent.get('/api/learning/session').expect(200)
    expect(resumed.body.sessionId).toBe(firstSession.body.sessionId)

    const firstItem = firstSession.body.items[0]
    const outOfOrder = await agent
      .post('/api/learning/records')
      .send({ sessionId: firstSession.body.sessionId, wordId: firstSession.body.items[1].word.id })
      .expect(409)
    expect(outOfOrder.body.code).toBe('LEARNING_ITEM_OUT_OF_ORDER')

    const [recorded, concurrentRetry] = await Promise.all([
      agent
        .post('/api/learning/records')
        .send({
          sessionId: firstSession.body.sessionId,
          wordId: firstItem.word.id,
          score: null,
          processData: null,
        })
        .expect(201),
      agent
        .post('/api/learning/records')
        .send({ sessionId: firstSession.body.sessionId, wordId: firstItem.word.id })
        .expect(201),
    ])

    expect(recorded.body).toEqual({
      recorded: true,
      recordedAt: '2026-08-09T08:00:00.000Z',
      currentIndex: 1,
      completed: false,
      itemType: 'new',
    })
    expect(concurrentRetry.body).toEqual(recorded.body)

    await agent
      .post('/api/learning/records')
      .send({ sessionId: firstSession.body.sessionId, wordId: firstItem.word.id })
      .expect(201, recorded.body)

    const progressed = await agent.get('/api/learning/session').expect(200)
    expect(progressed.body.currentIndex).toBe(1)
    expect(progressed.body.items[0].recorded).toBe(true)

    await agent.get(firstItem.word.audioUrl).expect(200).expect('Content-Type', /audio\/mpeg/)
    const escapedAudio = await agent.get('/api/audio/escape-word').expect(400)
    expect(escapedAudio.body.code).toBe('AUDIO_PATH_INVALID')

    const feedback = await agent
      .post('/api/learning/feedback')
      .send({
        wordId: firstItem.word.id,
        sessionId: firstSession.body.sessionId,
        items: [
          {
            issueType: 'image_mismatch',
            note: '图片更像越野跑，不是城市马拉松',
          },
          {
            issueType: 'definition_incomplete',
            note: '缺少动词义项',
          },
        ],
      })
      .expect(201)
    expect(feedback.body).toMatchObject({
      wordId: firstItem.word.id,
      lemma: 'word-1',
      sessionId: firstSession.body.sessionId,
    })
    expect(feedback.body.items).toHaveLength(2)
    expect(feedback.body.items).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          issueType: 'image_mismatch',
          note: '图片更像越野跑，不是城市马拉松',
          status: 'open',
        }),
        expect.objectContaining({
          issueType: 'definition_incomplete',
          note: '缺少动词义项',
          status: 'open',
        }),
      ]),
    )
    expect(typeof feedback.body.createdAt).toBe('string')

    const listed = await agent.get('/api/learning/feedback?issueType=image_mismatch').expect(200)
    expect(listed.body.items).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          wordId: firstItem.word.id,
          issueType: 'image_mismatch',
          note: '图片更像越野跑，不是城市马拉松',
          status: 'open',
        }),
      ]),
    )
    expect(listed.body.summary).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          wordId: firstItem.word.id,
          lemma: 'word-1',
          issueType: 'image_mismatch',
          count: 1,
        }),
      ]),
    )

    const unknownWord = await agent
      .post('/api/learning/feedback')
      .send({
        wordId: 'missing-word',
        items: [{ issueType: 'definition_incomplete' }],
      })
      .expect(404)
    expect(unknownWord.body.code).toBe('WORD_NOT_FOUND')

    await agent.post('/api/auth/logout').expect(204)
    await agent.get('/api/auth/me').expect(401)

    const business = new Database(learningDbPath, { readonly: true })
    expect(business.prepare('SELECT COUNT(*) AS count FROM learning_records').get()).toEqual({ count: 1 })
    expect(business.prepare('SELECT consumed_at FROM verification_codes LIMIT 1').get()).toEqual({
      consumed_at: '2026-08-09T08:00:00.000Z',
    })
    expect(business.prepare('SELECT token_hash FROM sessions LIMIT 1').get()).toEqual({
      token_hash: createHash('sha256').update(rawSessionToken).digest('hex'),
    })
    business.close()

    const login = await agent
      .post('/api/auth/login')
      .send({ email: ' STUDENT@example.com ', password: 'student123' })
      .expect(201)
    expect(login.body.user).toMatchObject({ email: 'student@example.com', learningStage: 'high' })
    await agent.get('/api/auth/me').expect(200, login.body)
  })

  it('rejects starting learning until the supported stage is selected', async () => {
    const agent = await registerUser(app, 'nostage@example.com')

    const response = await agent.get('/api/learning/session').expect(409)

    expect(response.body.code).toBe('LEARNING_STAGE_REQUIRED')
  })

  it('rate limits verification codes and makes them single-use', async () => {
    const agent = request.agent(app.getHttpServer())
    const first = await agent
      .post('/api/auth/verification-codes')
      .send({ email: 'rate@example.com' })
      .expect(201)

    const rateLimited = await agent
      .post('/api/auth/verification-codes')
      .send({ email: 'rate@example.com' })
      .expect(429)
    expect(rateLimited.body.code).toBe('VERIFICATION_CODE_RATE_LIMITED')
    expect(rateLimited.headers['retry-after']).toBe('60')

    await agent
      .post('/api/auth/register')
      .send({ email: 'rate@example.com', password: 'student123', verificationCode: first.body.developmentCode })
      .expect(201)

    await request(app.getHttpServer())
      .post('/api/auth/register')
      .send({ email: 'another@example.com', password: 'student123', verificationCode: first.body.developmentCode })
      .expect(400)
  })

  it('locks a verification code after five invalid attempts', async () => {
    const agent = request.agent(app.getHttpServer())
    const verification = await agent
      .post('/api/auth/verification-codes')
      .send({ email: 'attempts@example.com' })
      .expect(201)
    const wrongCode = verification.body.developmentCode === '000000' ? '000001' : '000000'

    for (let attempt = 1; attempt <= 5; attempt += 1) {
      const response = await agent
        .post('/api/auth/register')
        .send({ email: 'attempts@example.com', password: 'student123', verificationCode: wrongCode })
        .expect(400)
      expect(response.body.code).toBe(
        attempt === 5 ? 'VERIFICATION_CODE_ATTEMPTS_EXCEEDED' : 'VERIFICATION_CODE_INVALID',
      )
      expect(response.body.attemptsRemaining).toBe(5 - attempt)
    }

    const locked = await agent
      .post('/api/auth/register')
      .send({
        email: 'attempts@example.com',
        password: 'student123',
        verificationCode: verification.body.developmentCode,
      })
      .expect(400)
    expect(locked.body.code).toBe('VERIFICATION_CODE_ATTEMPTS_EXCEEDED')
  })

  it('does not expose a development code when production delivery is not configured', async () => {
    const moduleRef = await Test.createTestingModule({
      imports: [
        AppModule.register({
          learningDbPath: join(workspace, 'production.sqlite'),
          vocabularyDbPath,
          workspaceRoot: workspace,
          nodeEnv: 'production',
        }),
      ],
    }).compile()
    const productionApp = moduleRef.createNestApplication()
    configureApp(productionApp, {})
    await productionApp.init()

    try {
      const response = await request(productionApp.getHttpServer())
        .post('/api/auth/verification-codes')
        .send({ email: 'production@example.com' })
        .expect(503)
      expect(response.body.code).toBe('VERIFICATION_DELIVERY_NOT_CONFIGURED')
      expect(response.body).not.toHaveProperty('developmentCode')
    } finally {
      await productionApp.close()
    }
  })

  it('skips email delivery in development and exposes the code instead', async () => {
    const sender = vi.fn().mockResolvedValue(undefined)
    const devApp = await createApplication({
      learningDbPath: join(workspace, 'dev-delivery.sqlite'),
      vocabularyDbPath,
      workspaceRoot: workspace,
      nodeEnv: 'development',
      now: () => new Date(currentTime),
      verificationCodeSender: sender,
    })

    try {
      const response = await request(devApp.getHttpServer())
        .post('/api/auth/verification-codes')
        .send({ email: 'dev-delivery@example.com' })
        .expect(201)
      expect(response.body.developmentCode).toMatch(/^\d{6}$/)
      expect(sender).not.toHaveBeenCalled()
    } finally {
      await devApp.close()
    }
  })

  it('delivers production codes through the configured sender without exposing them', async () => {
    const sender = vi.fn().mockResolvedValue(undefined)
    const productionApp = await createApplication({
      learningDbPath: join(workspace, 'production-delivery.sqlite'),
      vocabularyDbPath,
      workspaceRoot: workspace,
      nodeEnv: 'production',
      now: () => new Date(currentTime),
      verificationCodeSender: sender,
    })

    try {
      const response = await request(productionApp.getHttpServer())
        .post('/api/auth/verification-codes')
        .send({ email: ' Delivered@Example.COM ' })
        .expect(201)
      expect(response.body).not.toHaveProperty('developmentCode')
      expect(sender).toHaveBeenCalledWith('delivered@example.com', expect.stringMatching(/^\d{6}$/))
    } finally {
      await productionApp.close()
    }
  })

  it('rolls back failed production delivery so the same email can retry immediately', async () => {
    const sender = vi.fn().mockRejectedValueOnce(new Error('SMTP unavailable')).mockResolvedValue(undefined)
    const productionApp = await createApplication({
      learningDbPath: join(workspace, 'production-retry.sqlite'),
      vocabularyDbPath,
      workspaceRoot: workspace,
      nodeEnv: 'production',
      now: () => new Date(currentTime),
      verificationCodeSender: sender,
    })

    try {
      await request(productionApp.getHttpServer())
        .post('/api/auth/verification-codes')
        .send({ email: 'retry-delivery@example.com' })
        .expect(502)
      await request(productionApp.getHttpServer())
        .post('/api/auth/verification-codes')
        .send({ email: 'retry-delivery@example.com' })
        .expect(201)
      expect(sender).toHaveBeenCalledTimes(2)
    } finally {
      await productionApp.close()
    }
  })

  it('limits verification requests by email and IP windows with retry metadata', async () => {
    for (let requestNumber = 0; requestNumber < 5; requestNumber += 1) {
      await request(app.getHttpServer())
        .post('/api/auth/verification-codes')
        .send({ email: 'email-window@example.com' })
        .expect(201)
      currentTime = new Date(currentTime.getTime() + 61_000)
    }
    const emailLimited = await request(app.getHttpServer())
      .post('/api/auth/verification-codes')
      .send({ email: 'email-window@example.com' })
      .expect(429)
    expect(emailLimited.body.code).toBe('VERIFICATION_EMAIL_RATE_LIMITED')
    expect(Number(emailLimited.headers['retry-after'])).toBeGreaterThan(0)

    const ipApp = await createApplication({
      learningDbPath: join(workspace, 'ip-limit.sqlite'),
      vocabularyDbPath,
      workspaceRoot: workspace,
      nodeEnv: 'development',
      now: () => new Date(currentTime),
    })
    try {
      for (let requestNumber = 0; requestNumber < 20; requestNumber += 1) {
        await request(ipApp.getHttpServer())
          .post('/api/auth/verification-codes')
          .set('X-Forwarded-For', `203.0.113.${requestNumber + 1}`)
          .send({ email: `ip-${requestNumber}@example.com` })
          .expect(201)
      }
      const ipLimited = await request(ipApp.getHttpServer())
        .post('/api/auth/verification-codes')
        .set('X-Forwarded-For', '198.51.100.10')
        .send({ email: 'ip-over-limit@example.com' })
        .expect(429)
      expect(ipLimited.body.code).toBe('VERIFICATION_IP_RATE_LIMITED')
      expect(Number(ipLimited.headers['retry-after'])).toBeGreaterThan(0)
    } finally {
      await ipApp.close()
    }
  })

  it('limits failed logins by normalized email and IP and resets failures after success', async () => {
    const agent = await registerUser(app, 'login-limit@example.com')
    await agent.post('/api/auth/logout').expect(204)

    for (let attempt = 0; attempt < 4; attempt += 1) {
      await agent
        .post('/api/auth/login')
        .send({ email: ' LOGIN-LIMIT@example.com ', password: 'wrong-password' })
        .expect(401)
    }
    await agent
      .post('/api/auth/login')
      .send({ email: 'login-limit@example.com', password: 'student123' })
      .expect(201)
    await agent.post('/api/auth/logout').expect(204)

    for (let attempt = 0; attempt < 4; attempt += 1) {
      await agent
        .post('/api/auth/login')
        .send({ email: 'login-limit@example.com', password: 'wrong-password' })
        .expect(401)
    }
    const limited = await agent
      .post('/api/auth/login')
      .send({ email: 'login-limit@example.com', password: 'wrong-password' })
      .expect(429)
    expect(limited.body.code).toBe('LOGIN_EMAIL_RATE_LIMITED')
    expect(limited.headers['retry-after']).toBe('900')
    await agent
      .post('/api/auth/login')
      .send({ email: 'login-limit@example.com', password: 'student123' })
      .expect(429)
  })

  it('enforces independent login limits for one email across IPs and one IP across emails', async () => {
    const dimensionApp = await createApplication(
      {
        learningDbPath: join(workspace, 'login-dimensions.sqlite'),
        vocabularyDbPath,
        workspaceRoot: workspace,
        nodeEnv: 'development',
        now: () => new Date(currentTime),
      },
      { TRUST_PROXY_HOPS: '1' },
    )

    try {
      const agent = await registerUser(dimensionApp, 'dimension@example.com')
      await agent.post('/api/auth/logout').expect(204)
      for (let attempt = 0; attempt < 4; attempt += 1) {
        await agent
          .post('/api/auth/login')
          .set('X-Forwarded-For', `203.0.113.${attempt + 1}`)
          .send({ email: 'dimension@example.com', password: 'wrong-password' })
          .expect(401)
      }
      const emailLimited = await agent
        .post('/api/auth/login')
        .set('X-Forwarded-For', '203.0.113.99')
        .send({ email: 'dimension@example.com', password: 'wrong-password' })
        .expect(429)
      expect(emailLimited.body.code).toBe('LOGIN_EMAIL_RATE_LIMITED')

      for (let attempt = 0; attempt < 19; attempt += 1) {
        await request(dimensionApp.getHttpServer())
          .post('/api/auth/login')
          .set('X-Forwarded-For', '198.51.100.77')
          .send({ email: `missing-${attempt}@example.com`, password: 'wrong-password' })
          .expect(401)
      }
      const ipLimited = await request(dimensionApp.getHttpServer())
        .post('/api/auth/login')
        .set('X-Forwarded-For', '198.51.100.77')
        .send({ email: 'missing-over-limit@example.com', password: 'wrong-password' })
        .expect(429)
      expect(ipLimited.body.code).toBe('LOGIN_IP_RATE_LIMITED')
    } finally {
      await dimensionApp.close()
    }
  })

  it('rolls back the user and code consumption when atomic session insertion fails', async () => {
    const atomicDbPath = join(workspace, 'atomic-register.sqlite')
    const atomicApp = await createApplication({
      learningDbPath: atomicDbPath,
      vocabularyDbPath,
      workspaceRoot: workspace,
      nodeEnv: 'development',
      now: () => new Date(currentTime),
      sessionTokenFactory: () => 'fixed-session-token',
    })

    try {
      await registerUser(atomicApp, 'first-atomic@example.com')
      const secondAgent = request.agent(atomicApp.getHttpServer())
      const verification = await secondAgent
        .post('/api/auth/verification-codes')
        .send({ email: 'second-atomic@example.com' })
        .expect(201)
      const failedRegistration = await secondAgent
        .post('/api/auth/register')
        .send({
          email: 'second-atomic@example.com',
          password: 'student123',
          verificationCode: verification.body.developmentCode,
        })
        .expect(500)
      expect(failedRegistration.body.code).toBe('REGISTRATION_TRANSACTION_FAILED')

      const database = new Database(atomicDbPath, { readonly: true })
      expect(database.prepare('SELECT id FROM users WHERE email = ?').get('second-atomic@example.com')).toBeUndefined()
      expect(database.prepare('SELECT consumed_at FROM verification_codes WHERE email = ?').get('second-atomic@example.com')).toEqual({
        consumed_at: null,
      })
      database.close()
    } finally {
      await atomicApp.close()
    }
  })

  it('does not allow another user to record an item from someone else session', async () => {
    const owner = await registerUser(app, 'owner@example.com')
    await owner.patch('/api/users/me/stage').send({ stage: 'high' }).expect(200)
    const session = await owner.get('/api/learning/session').expect(200)

    const other = await registerUser(app, 'other@example.com')
    await other.patch('/api/users/me/stage').send({ stage: 'high' }).expect(200)
    const response = await other
      .post('/api/learning/records')
      .send({ sessionId: session.body.sessionId, wordId: session.body.items[0].word.id })
      .expect(404)

    expect(response.body.code).toBe('LEARNING_SESSION_ITEM_NOT_FOUND')
  })

  it('completes a session only after its final item is recorded', async () => {
    const agent = await registerUser(app, 'complete@example.com')
    await agent.patch('/api/users/me/stage').send({ stage: 'high' }).expect(200)
    const session = await agent.get('/api/learning/session').expect(200)

    for (const [index, item] of session.body.items.entries()) {
      const response = await agent
        .post('/api/learning/records')
        .send({ sessionId: session.body.sessionId, wordId: item.word.id })
        .expect(201)
      expect(response.body.currentIndex).toBe(index + 1)
      expect(response.body.completed).toBe(index === session.body.items.length - 1)
    }

    const business = new Database(learningDbPath, { readonly: true })
    expect(business.prepare('SELECT status, current_index FROM learning_sessions WHERE id = ?').get(session.body.sessionId)).toEqual({
      status: 'completed',
      current_index: session.body.items.length,
    })
    business.close()
  })

  it('returns structured senses, Tatoeba provenance, and distinct inflection types', async () => {
    const agent = await registerUser(app, 'details@example.com')
    await agent.patch('/api/users/me/stage').send({ stage: 'high' }).expect(200)

    let aid:
      | {
          word: {
            definitions: string[]
            senses: unknown[]
            examples: unknown[]
            forms: unknown[]
          }
        }
      | undefined
    for (let attempt = 0; attempt < 3 && !aid; attempt += 1) {
      const session = await agent.get('/api/learning/session').expect(200)
      aid = session.body.items.find((item: { word: { lemma: string } }) => item.word.lemma === 'aid')
      if (aid) break
      for (const item of session.body.items) {
        await agent
          .post('/api/learning/records')
          .send({ sessionId: session.body.sessionId, wordId: item.word.id })
          .expect(201)
      }
    }

    expect(aid?.word).toMatchObject({
      definitions: ['n. 援助；帮助；救援物资', 'vi. & vt. （formal）帮助；援助'],
      senses: [
        { id: 263, partOfSpeech: 'n.', definitionZh: '援助；帮助；救援物资' },
        { id: 264, partOfSpeech: 'vi. & vt.', definitionZh: '（formal）帮助；援助' },
      ],
      examples: [
        {
          id: 1,
          senseId: null,
          sentence: 'Perhaps you will seek his aid.',
          translationZh: '你也许要寻求他的帮助。',
          source: {
            provider: 'Tatoeba',
            sentenceId: 2403393,
            translationId: 2394810,
            owner: 'FeuDRenais2',
            license: 'CC BY 2.0 FR',
            translationOwner: 'fenfang557',
            translationLicense: 'CC BY 2.0 FR',
            url: 'https://tatoeba.org/en/sentences/show/2403393',
          },
        },
      ],
      forms: [
        { type: 'past_participle', value: 'aided', status: 'pending' },
        { type: 'past_tense', value: 'aided', status: 'pending' },
        { type: 'present_participle', value: 'aiding', status: 'pending' },
        { type: 'third_person_singular', value: 'aids', status: 'pending' },
      ],
    })
  })

  it('returns NO_WORDS_AVAILABLE after all vocabulary has been learned and nothing is due', async () => {
    const agent = await registerUser(app, 'exhausted@example.com')
    await agent.patch('/api/users/me/stage').send({ stage: 'high' }).expect(200)

    for (let sessionNumber = 0; sessionNumber < 5; sessionNumber += 1) {
      const sessionResponse = await agent.get('/api/learning/session')
      if (sessionResponse.status === 404) {
        expect(sessionResponse.body.code).toBe('NO_WORDS_AVAILABLE')
        return
      }
      expect(sessionResponse.status).toBe(200)
      for (const item of sessionResponse.body.items) {
        await agent
          .post('/api/learning/records')
          .send({ sessionId: sessionResponse.body.sessionId, wordId: item.word.id })
          .expect(201)
      }
    }

    const exhausted = await agent.get('/api/learning/session').expect(404)
    expect(exhausted.body.code).toBe('NO_WORDS_AVAILABLE')
  })
})

async function createApplication(
  options: AppOptionsInput,
  environment: Record<string, string | undefined> = {},
) {
  const moduleRef = await Test.createTestingModule({ imports: [AppModule.register(options)] }).compile()
  const configuredApp = moduleRef.createNestApplication()
  configureApp(configuredApp, environment)
  await configuredApp.init()
  return configuredApp
}

async function registerUser(app: INestApplication, email: string) {
  const agent = request.agent(app.getHttpServer())
  const verification = await agent.post('/api/auth/verification-codes').send({ email }).expect(201)
  await agent
    .post('/api/auth/register')
    .send({ email, password: 'student123', verificationCode: verification.body.developmentCode })
    .expect(201)
  return agent
}

function createVocabularyFixture(databasePath: string, workspaceRoot: string) {
  mkdirSync(join(workspaceRoot, 'data'), { recursive: true })
  // 仅 AI 助记图会被返回（word-1 有图、其余词条无图返回 null）
  mkdirSync(join(workspaceRoot, 'frontend/public/images/ai-words'), { recursive: true })
  writeFileSync(
    join(workspaceRoot, 'frontend/public/images/ai-words/word-1.png'),
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00]),
  )
  const database = new Database(databasePath)
  database.exec(`
    CREATE TABLE textbooks (id TEXT PRIMARY KEY, title TEXT NOT NULL);
    CREATE TABLE units (id TEXT PRIMARY KEY, code TEXT NOT NULL, title TEXT NOT NULL, ordinal INTEGER NOT NULL);
    CREATE TABLE word_entries (
      id TEXT PRIMARY KEY,
      textbook_id TEXT NOT NULL,
      unit_id TEXT NOT NULL,
      lemma TEXT NOT NULL,
      display_order INTEGER
    );
    CREATE TABLE word_senses (
      id INTEGER PRIMARY KEY,
      entry_id TEXT NOT NULL,
      part_of_speech TEXT NOT NULL,
      definition_zh TEXT NOT NULL
    );
    CREATE TABLE pronunciations (id INTEGER PRIMARY KEY, entry_id TEXT NOT NULL, variant TEXT, ipa TEXT);
    CREATE TABLE pronunciation_enrichments (
      id INTEGER PRIMARY KEY,
      entry_id TEXT NOT NULL,
      phonetic_text TEXT,
      audio_path TEXT,
      status TEXT NOT NULL
    );
    CREATE TABLE sources (id TEXT PRIMARY KEY, provider TEXT NOT NULL);
    CREATE TABLE word_examples (
      id INTEGER PRIMARY KEY,
      entry_id TEXT NOT NULL,
      sense_id INTEGER,
      source_id TEXT NOT NULL,
      sentence TEXT NOT NULL,
      translation_zh TEXT,
      sentence_id INTEGER NOT NULL,
      translation_id INTEGER,
      owner TEXT,
      license TEXT NOT NULL,
      translation_owner TEXT,
      translation_license TEXT,
      source_url TEXT NOT NULL,
      captured_at TEXT NOT NULL,
      verification_status TEXT NOT NULL
    );
    CREATE TABLE word_forms (
      id INTEGER PRIMARY KEY,
      entry_id TEXT NOT NULL,
      form_type TEXT NOT NULL,
      form TEXT NOT NULL,
      verification_status TEXT NOT NULL
    );
    CREATE TABLE form_enrichments (
      id INTEGER PRIMARY KEY,
      entry_id TEXT NOT NULL,
      form_type TEXT NOT NULL,
      form TEXT NOT NULL,
      review_status TEXT NOT NULL
    );
    CREATE TABLE word_morphology (
      id INTEGER PRIMARY KEY,
      entry_id TEXT NOT NULL,
      segments_json TEXT NOT NULL,
      gloss_zh TEXT,
      verification_status TEXT NOT NULL
    );
    CREATE TABLE word_form_examples (
      id INTEGER PRIMARY KEY,
      entry_id TEXT NOT NULL,
      form TEXT NOT NULL,
      form_type TEXT NOT NULL,
      part_of_speech TEXT,
      sentence TEXT NOT NULL,
      translation_zh TEXT,
      sentence_id INTEGER NOT NULL,
      translation_id INTEGER,
      owner TEXT,
      license TEXT NOT NULL,
      translation_owner TEXT,
      translation_license TEXT,
      source_url TEXT NOT NULL,
      captured_at TEXT NOT NULL,
      verification_status TEXT NOT NULL
    );
    INSERT INTO textbooks VALUES ('pep-2019-b1', '普通高中教科书·英语（必修第一册）');
    INSERT INTO units VALUES ('unit-a', 'u1', 'Unit One', 1), ('unit-b', 'u2', 'Unit Two', 2);
    INSERT INTO sources VALUES ('source-tatoeba-cc-sentences', 'Tatoeba');
  `)

  const audioDirectory = join(workspaceRoot, 'data/audio')
  mkdirSync(audioDirectory, { recursive: true })
  const insertWord = database.prepare('INSERT INTO word_entries VALUES (?, ?, ?, ?, ?)')
  const insertSense = database.prepare('INSERT INTO word_senses VALUES (?, ?, ?, ?)')
  const insertPronunciation = database.prepare('INSERT INTO pronunciations VALUES (?, ?, ?, ?)')
  const insertAudio = database.prepare('INSERT INTO pronunciation_enrichments VALUES (?, ?, ?, ?, ?)')
  for (let index = 1; index <= 12; index += 1) {
    const id = `word-${index}`
    const audioPath = `data/audio/${id}.mp3`
    writeFileSync(join(workspaceRoot, audioPath), Buffer.from('ID3fixture'))
    insertWord.run(id, 'pep-2019-b1', 'unit-a', id, index)
    insertSense.run(index, id, 'n.', `含义 ${index}`)
    insertPronunciation.run(index, id, 'US', `/${id}/`)
    insertAudio.run(index, id, null, audioPath, 'downloaded_pending')
  }
  insertWord.run('aid-entry', 'pep-2019-b1', 'unit-a', 'aid', 5)
  insertSense.run(263, 'aid-entry', 'n.', '援助；帮助；救援物资')
  insertSense.run(264, 'aid-entry', 'vi. & vt.', '（formal）帮助；援助')
  insertPronunciation.run(263, 'aid-entry', 'US', '/eɪd/')
  database.prepare(
    `INSERT INTO word_examples
      (id, entry_id, sense_id, source_id, sentence, translation_zh, sentence_id,
       translation_id, owner, license, translation_owner, translation_license,
       source_url, captured_at, verification_status)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
  ).run(
    1,
    'aid-entry',
    null,
    'source-tatoeba-cc-sentences',
    'Perhaps you will seek his aid.',
    '你也许要寻求他的帮助。',
    2403393,
    2394810,
    'FeuDRenais2',
    'CC BY 2.0 FR',
    'fenfang557',
    'CC BY 2.0 FR',
    'https://tatoeba.org/en/sentences/show/2403393',
    '2026-08-09T08:00:00Z',
    'pending',
  )
  const insertForm = database.prepare('INSERT INTO form_enrichments VALUES (?, ?, ?, ?, ?)')
  insertForm.run(1, 'aid-entry', 'past_tense', 'aided', 'pending')
  insertForm.run(2, 'aid-entry', 'past_participle', 'aided', 'pending')
  insertForm.run(3, 'aid-entry', 'present_participle', 'aiding', 'pending')
  insertForm.run(4, 'aid-entry', 'third_person_singular', 'aids', 'pending')
  database.prepare(
    'INSERT INTO word_morphology (entry_id, segments_json, gloss_zh, verification_status) VALUES (?, ?, ?, ?)',
  ).run(
    'aid-entry',
    JSON.stringify([
      { part: 'a', glossZh: '' },
      { part: 'id', glossZh: '' },
    ]),
    'a(去)＋id(看)',
    'pending',
  )
  database.prepare(
    `INSERT INTO word_form_examples
      (entry_id, form, form_type, part_of_speech, sentence, translation_zh,
       sentence_id, translation_id, owner, license, translation_owner,
       translation_license, source_url, captured_at, verification_status)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
  ).run(
    'aid-entry',
    'aided',
    'past_tense',
    'v.',
    'He aided the rescue effort.',
    '他帮助了救援工作。',
    555001,
    555002,
    'form-owner',
    'CC BY 2.0 FR',
    'trans-owner',
    'CC BY 2.0 FR',
    'https://tatoeba.org/en/sentences/show/555001',
    '2026-08-09T09:00:00Z',
    'pending',
  )
  writeFileSync(join(workspaceRoot, 'outside.mp3'), Buffer.from('ID3outside'))
  symlinkSync('../../outside.mp3', join(audioDirectory, 'escape.mp3'))
  insertWord.run('escape-word', 'pep-2019-b1', 'unit-b', 'escape', 1)
  insertSense.run(100, 'escape-word', 'v.', '逃离')
  insertPronunciation.run(100, 'escape-word', 'US', '/escape/')
  insertAudio.run(100, 'escape-word', null, 'data/audio/escape.mp3', 'downloaded_pending')
  database.close()
}
