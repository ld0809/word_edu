import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'

type JsonBody = Record<string, unknown> | null

function jsonResponse(status: number, body: JsonBody = null) {
  return new Response(body === null ? null : JSON.stringify(body), {
    status,
    headers: body === null ? undefined : { 'Content-Type': 'application/json' },
  })
}

const highSchoolUser = {
  id: 'user-1',
  email: 'student@example.com',
  learningStage: 'high',
  currentTextbookId: 'pep-2019-b1',
} as const

const session = {
  sessionId: 'session-1',
  currentIndex: 0,
  reviewCount: 1,
  newCount: 1,
  items: [
    {
      position: 0,
      type: 'review',
      recorded: false,
      word: {
        id: 'word-challenge',
        lemma: 'challenge',
        unit: { id: 'unit-1', code: '1', title: 'Unit 1' },
        ipa: '/ˈtʃælɪndʒ/',
        definitions: ['挑战', '艰巨任务'],
        senses: [
          { id: 1, partOfSpeech: 'n.', definitionZh: '挑战；艰巨任务' },
          { id: 2, partOfSpeech: 'vt.', definitionZh: '向……挑战' },
        ],
        examples: [
          {
            id: 101,
            senseId: 1,
            sentence: 'Learning a language is a rewarding challenge.',
            translationZh: '学习一门语言是一项值得付出的挑战。',
            source: {
              provider: 'Tatoeba',
              sentenceId: 101,
              translationId: 102,
              owner: 'example-owner',
              license: 'CC BY 2.0 FR',
              translationOwner: 'translation-owner',
              translationLicense: 'CC BY 2.0 FR',
              url: 'https://tatoeba.org/en/sentences/show/101',
            },
          },
          {
            id: 102,
            senseId: null,
            sentence: 'Climbing that mountain was a real challenge for us.',
            translationZh: '爬那座山对我们来说是一个真正的挑战。',
            source: {
              provider: 'LLM',
              sentenceId: 960000001,
              translationId: null,
              owner: 'In-house LLM-generated',
              license: 'In-house LLM-generated',
              translationOwner: null,
              translationLicense: null,
              url: 'data/primary-enrichment/llm-sentences/',
            },
          },
          {
            id: 103,
            senseId: null,
            sentence: 'The final challenge of the competition is to write a short story in English.',
            translationZh: null,
            source: {
              provider: 'Exam',
              sentenceId: 950000001,
              translationId: null,
              owner: 'dry-melon',
              license: 'CC BY 4.0',
              translationOwner: null,
              translationLicense: null,
              url: 'https://huggingface.co/datasets/dry-melon/Chinese-middle-school-English-exam-questions',
            },
          },
        ],
        forms: [
          { type: 'plural', value: 'challenges', status: 'pending' },
          { type: 'third_person_singular', value: 'challenges', status: 'pending' },
          { type: 'past_tense', value: 'challenged', status: 'pending' },
          { type: 'past_participle', value: 'challenged', status: 'pending' },
          { type: 'present_participle', value: 'challenging', status: 'pending' },
        ],
        audioUrl: '/api/audio/challenge.mp3',
        imageUrl: '/images/ai-words/word-challenge.png',
        imageAlt: '学习单词 challenge 的助记图',
        formExamples: [
          {
            form: 'challenged',
            formType: 'past_tense',
            partOfSpeech: 'v.',
            sentence: 'Being challenged in life is inevitable.',
            translationZh: '生活中受到挑战是不可避免的。',
            source: {
              provider: 'Tatoeba',
              sentenceId: 2001,
              translationId: 2002,
              owner: 'form-owner',
              license: 'CC BY 2.0 FR',
              translationOwner: 'trans-owner',
              translationLicense: 'CC BY 2.0 FR',
              url: 'https://tatoeba.org/en/sentences/show/2001',
            },
          },
        ],
        relatedWords: [
          {
            lemma: 'challenger',
            definitionZh: '挑战者',
            sentence: 'The challenger stood ready.',
            translationZh: '挑战者准备就绪。',
          },
        ],
        synonyms: [
          {
            synonym: 'task',
            distinctionZh: 'challenge 指具有难度的挑战；task 指一般的工作任务。',
            status: 'pending',
          },
        ],
      },
    },
    {
      position: 1,
      type: 'new',
      recorded: false,
      word: {
        id: 'word-campus',
        lemma: 'campus',
        unit: { id: 'unit-1', code: '1', title: 'Unit 1' },
        ipa: '/ˈkæmpəs/',
        definitions: ['校园', '校区'],
        senses: [],
        examples: [],
        forms: [],
        audioUrl: null,
        imageUrl: null,
        imageAlt: null,
        formExamples: [],
        synonyms: [],
        relatedWords: [],
      },
    },
  ],
}

function pathOf(input: RequestInfo | URL) {
  return new URL(typeof input === 'string' ? input : input.toString(), window.location.href)
    .pathname
}

function methodOf(init?: RequestInit) {
  return init?.method ?? 'GET'
}

const textbookOverview = {
  currentTextbookId: 'pep-2019-b1',
  textbooks: [
    {
      id: 'pep-2019-b1',
      title: '普通高中教科书·英语',
      label: '必修第一册',
      badge: 'B1',
      wordCount: 366,
      learnedCount: 0,
      percent: 0,
      availableNewWords: 10,
      dueReviews: 0,
      current: true,
      status: 'not_started',
    },
    {
      id: 'pep-2019-b2',
      title: '普通高中教科书·英语',
      label: '必修第二册',
      badge: 'B2',
      wordCount: 364,
      learnedCount: 0,
      percent: 0,
      availableNewWords: 0,
      dueReviews: 0,
      current: false,
      status: 'not_started',
    },
  ],
  nextTextbook: null,
  today: { learnedCount: 0, dueReviews: 0, newWords: 10 },
  streakDays: 0,
  dailyLearned: [],
}

function renderAt(path: string) {
  window.history.replaceState({}, '', path)
  return render(<App />)
}

describe('learning MVP routes', () => {
  beforeEach(() => {
    window.history.replaceState({}, '', '/')
  })

  it('shows a stable loading state while restoring the cookie session', async () => {
    let resolveRequest: (response: Response) => void = () => undefined
    vi.stubGlobal(
      'fetch',
      vi.fn(
        () =>
          new Promise<Response>((resolve) => {
            resolveRequest = resolve
          }),
      ),
    )

    renderAt('/learn/session')

    expect(screen.getByRole('status')).toHaveTextContent('正在恢复登录状态')
    expect(screen.queryByRole('heading', { name: '登录' })).not.toBeInTheDocument()

    resolveRequest(jsonResponse(401, { code: 'UNAUTHORIZED' }))
    expect(await screen.findByRole('heading', { name: '登录' })).toBeVisible()
  })

  it('routes a signed-in user without a stage to onboarding', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse(200, {
          user: { ...highSchoolUser, learningStage: null },
        }),
      ),
    )

    renderAt('/learn/session')

    expect(
      await screen.findByRole('heading', { name: '选择你的学习阶段' }),
    ).toBeVisible()
    expect(window.location.pathname).toBe('/onboarding/stage')
  })

  it('shows a safe login error without exposing server details', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') {
        return jsonResponse(401, { code: 'AUTHENTICATION_REQUIRED' })
      }
      if (path === '/api/auth/login') {
        return jsonResponse(401, {
          code: 'INVALID_CREDENTIALS',
          message: 'users table at /private/learning.sqlite',
        })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/login')
    await screen.findByRole('heading', { name: '登录' })
    await user.type(screen.getByLabelText('邮箱'), 'student@example.com')
    await user.type(screen.getByLabelText('密码'), 'wrong-password')
    await user.click(screen.getByRole('button', { name: '登录' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('邮箱或密码错误')
    expect(screen.queryByText(/private\/learning\.sqlite/)).not.toBeInTheDocument()
  })

  it('shows a friendly message when login is rate limited', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') {
        return jsonResponse(401, { code: 'AUTHENTICATION_REQUIRED' })
      }
      if (path === '/api/auth/login') {
        return jsonResponse(429, {
          code: 'LOGIN_EMAIL_RATE_LIMITED',
          message: 'rate bucket login:student@example.com',
        })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/login')
    await screen.findByRole('heading', { name: '登录' })
    await user.type(screen.getByLabelText('邮箱'), 'student@example.com')
    await user.type(screen.getByLabelText('密码'), 'study2026')
    await user.click(screen.getByRole('button', { name: '登录' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      '登录尝试次数过多，请稍后再试',
    )
    expect(screen.queryByText(/rate bucket/)).not.toBeInTheDocument()
  })

  it('registers with the emailed code and continues with the signed-in user', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') {
        return jsonResponse(401, { code: 'AUTHENTICATION_REQUIRED' })
      }
      if (path === '/api/auth/verification-codes') {
        return jsonResponse(201, {
          expiresInSeconds: 600,
          resendAfterSeconds: 60,
          developmentCode: '246810',
        })
      }
      if (path === '/api/auth/register' && methodOf(init) === 'POST') {
        return jsonResponse(201, {
          user: { ...highSchoolUser, learningStage: null },
        })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/register')
    await screen.findByRole('heading', { name: '创建账号' })
    await user.type(screen.getByLabelText('邮箱'), 'student@example.com')
    await user.click(screen.getByRole('button', { name: '发送验证码' }))
    expect(await screen.findByText('246810')).toBeVisible()
    await user.type(screen.getByLabelText('邮箱验证码'), '246810')
    await user.type(screen.getByLabelText('密码'), 'study2026')
    await user.type(screen.getByLabelText('确认密码'), 'study2026')
    await user.click(screen.getByRole('button', { name: '注册并继续' }))

    expect(
      await screen.findByRole('heading', { name: '选择你的学习阶段' }),
    ).toBeVisible()
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/auth/register',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          email: 'student@example.com',
          password: 'study2026',
          verificationCode: '246810',
        }),
      }),
    )
  })

  it('blocks middle school but saves elementary and high school stages', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') {
        return jsonResponse(200, {
          user: { ...highSchoolUser, learningStage: null },
        })
      }
      if (path === '/api/users/me/stage' && methodOf(init) === 'PATCH') {
        return jsonResponse(200, { user: highSchoolUser })
      }
      if (path === '/api/learning/textbooks') return jsonResponse(200, textbookOverview)
      if (path === '/api/learning/session') return jsonResponse(200, session)
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/onboarding/stage')
    await screen.findByRole('heading', { name: '选择你的学习阶段' })

    // 初中暂未开放：提示并禁用提交
    await user.click(screen.getByRole('radio', { name: /初中/ }))
    expect(screen.getByRole('alert')).toHaveTextContent('当前仅支持小学与高中阶段学习')
    expect(screen.getByRole('button', { name: '开始学习' })).toBeDisabled()

    // 小学已开放：不再出现告警
    await user.click(screen.getByRole('radio', { name: /小学/ }))
    expect(
      await screen.findByRole('button', { name: '开始学习' }),
    ).toBeEnabled()

    await user.click(screen.getByRole('radio', { name: /高中/ }))
    await user.click(screen.getByRole('button', { name: '开始学习' }))

    // 阶段保存后进入选册引导
    expect(
      await screen.findByRole('heading', { name: '你正在使用哪一册教材？' }),
    ).toBeVisible()
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/users/me/stage',
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({ stage: 'high' }),
      }),
    )
  })

  it('records before advancing and never records an item twice', async () => {
    let resolveRecord: (response: Response) => void = () => undefined
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') {
        return Promise.resolve(jsonResponse(200, { user: highSchoolUser }))
      }
      if (path === '/api/learning/session') {
        return Promise.resolve(jsonResponse(200, session))
      }
      if (path === '/api/learning/records' && methodOf(init) === 'POST') {
        return new Promise<Response>((resolve) => {
          resolveRecord = resolve
        })
      }
      return Promise.resolve(jsonResponse(404))
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/learn/session')
    expect(await screen.findByRole('heading', { name: 'challenge' })).toBeVisible()
    const definitionHeading = screen.getByRole('heading', { name: '释义' })
    expect(definitionHeading).toBeVisible()
    expect(screen.queryByRole('button', { name: '查看释义' })).not.toBeInTheDocument()
    expect(screen.getByText('挑战；艰巨任务')).toBeVisible()
    expect(screen.getByText('向……挑战')).toBeVisible()
    // 例句中目标词被 <mark> 高亮拆分，用整段文本匹配
    expect(
      screen.getByText(
        (_, element) => element?.textContent === 'Learning a language is a rewarding challenge.',
      ),
    ).toBeVisible()
    expect(screen.getByText('学习一门语言是一项值得付出的挑战。')).toBeVisible()
    expect(screen.getAllByRole('link', { name: '来源：Tatoeba' }).length).toBeGreaterThan(0)
    // A：LLM 仿写例句 / B：考试真题例句 分组展示
    expect(screen.getByText('A · LLM仿写例句')).toBeVisible()
    expect(screen.getByText('B · 考试真题例句')).toBeVisible()
    expect(screen.getByText('来源：LLM 仿写')).toBeVisible()
    expect(screen.getByRole('link', { name: '来源：中学考试真题' })).toBeVisible()
    expect(screen.queryByText(/CC BY 2\.0 FR/)).not.toBeInTheDocument()
    // 词卡仅展示 AI 助记图（网络图/SVG 图不再返回）；campus 无 AI 图时不渲染图片区
    expect(
      screen.getByRole('img', { name: '学习单词 challenge 的助记图' }),
    ).toBeVisible()
    expect(
      screen.queryByRole('img', { name: '学习单词 campus 的插图' }),
    ).not.toBeInTheDocument()
    expect(screen.getByText('过去式')).toBeVisible()
    // 过去式/过去分词两个词形 + 词形例句高亮拆分
    expect(screen.getAllByText('challenged').length).toBeGreaterThanOrEqual(2)
    expect(screen.getByText('词形参考，待复核')).toBeVisible()
    await user.click(screen.getByRole('button', { name: '下一个单词' }))

    expect(screen.getByRole('button', { name: '正在保存学习记录' })).toBeDisabled()
    expect(screen.getByRole('heading', { name: 'challenge' })).toBeVisible()

    resolveRecord(
      jsonResponse(201, { recorded: true, currentIndex: 1, completed: false }),
    )
    const campusHeading = await screen.findByRole('heading', { name: 'campus' })
    expect(campusHeading).toBeVisible()
    expect(campusHeading).toHaveFocus()
    expect(
      screen.queryByRole('img', { name: '学习单词 campus 的插图' }),
    ).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: '上一个单词' }))
    expect(screen.getByRole('heading', { name: 'challenge' })).toBeVisible()
    await user.click(screen.getByRole('button', { name: '下一个单词' }))
    expect(screen.getByRole('heading', { name: 'campus' })).toBeVisible()

    const recordCalls = fetchMock.mock.calls.filter(
      ([input, init]) =>
        pathOf(input as RequestInfo | URL) === '/api/learning/records' &&
        methodOf(init as RequestInit | undefined) === 'POST',
    )
    expect(recordCalls).toHaveLength(1)
  })

  it('self-test mode hides definitions until reveal', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') return jsonResponse(200, session)
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/learn/session')
    await screen.findByRole('heading', { name: 'challenge' })
    // 默认展示释义与例句
    expect(screen.getByText('挑战；艰巨任务')).toBeVisible()
    expect(
      screen.getByText(
        (_, element) => element?.textContent === 'Learning a language is a rewarding challenge.',
      ),
    ).toBeVisible()

    // 打开自测模式：释义/例句隐藏，出现揭示按钮
    await user.click(screen.getByRole('switch', { name: '自测模式' }))
    expect(screen.queryByRole('heading', { name: '释义' })).not.toBeInTheDocument()
    expect(screen.queryByText('挑战；艰巨任务')).not.toBeInTheDocument()
    expect(
      screen.queryByText(
        (_, element) => element?.textContent === 'Learning a language is a rewarding challenge.',
      ),
    ).not.toBeInTheDocument()
    const revealButton = screen.getByRole('button', { name: '查看释义' })
    expect(revealButton).toBeVisible()

    // 揭示后恢复全部内容
    await user.click(revealButton)
    expect(screen.getByRole('heading', { name: '释义' })).toBeVisible()
    expect(screen.getByText('挑战；艰巨任务')).toBeVisible()
    expect(
      screen.getByText(
        (_, element) => element?.textContent === 'Learning a language is a rewarding challenge.',
      ),
    ).toBeVisible()
  })

  it('keeps the current word visible and allows retry after a save failure', async () => {
    let recordAttempt = 0
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') return jsonResponse(200, session)
      if (path === '/api/learning/records') {
        recordAttempt += 1
        return recordAttempt === 1
          ? jsonResponse(503, { code: 'SERVICE_UNAVAILABLE' })
          : jsonResponse(201, { recorded: true, currentIndex: 1, completed: false })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/learn/session')
    await screen.findByRole('heading', { name: 'challenge' })
    await user.click(screen.getByRole('button', { name: '下一个单词' }))

    const navigation = screen.getByRole('navigation', { name: '单词学习导航' })
    expect(await within(navigation).findByRole('alert')).toHaveTextContent(
      '学习记录保存失败',
    )
    expect(navigation.closest('.learning-workspace')).toHaveClass('has-save-error')
    expect(screen.getByRole('heading', { name: 'challenge' })).toBeVisible()
    await user.click(screen.getByRole('button', { name: '重试保存' }))
    expect(await screen.findByRole('heading', { name: 'campus' })).toBeVisible()
  })

  it('shows completion only after the final record is stored', async () => {
    const finalSession = {
      ...session,
      reviewCount: 0,
      newCount: 1,
      items: [session.items[1]],
    }
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') return jsonResponse(200, finalSession)
      if (path === '/api/learning/records') {
        return jsonResponse(201, { recorded: true, currentIndex: 1, completed: true })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/learn/session')
    await screen.findByRole('heading', { name: 'campus' })
    await user.click(screen.getByRole('button', { name: '完成本次学习' }))

    expect(await screen.findByText('本次学习已完成')).toBeVisible()
  })

  it('shows a retry action when the session cannot be loaded', async () => {
    let sessionAttempt = 0
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') {
        sessionAttempt += 1
        return sessionAttempt === 1
          ? jsonResponse(500, { message: 'database path: /secret/app.sqlite' })
          : jsonResponse(200, session)
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/learn/session')
    expect(await screen.findByText('暂时无法加载学习内容')).toBeVisible()
    expect(screen.queryByText(/secret\/app\.sqlite/)).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: '重新加载' }))
    expect(await screen.findByRole('heading', { name: 'challenge' })).toBeVisible()
  })

  it('shows the empty learning state when no words are available', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') {
        return jsonResponse(404, {
          code: 'NO_WORDS_AVAILABLE',
          message: 'query failed at /private/vocabulary.sqlite',
        })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderAt('/learn/session')

    expect(await screen.findByText('今天没有待学习的单词')).toBeVisible()
    expect(screen.queryByText('暂时无法加载学习内容')).not.toBeInTheDocument()
    expect(screen.queryByText(/private\/vocabulary\.sqlite/)).not.toBeInTheDocument()
  })

  it('returns to login when loading a learning session gets a 401', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') {
        return jsonResponse(401, {
          code: 'SESSION_INVALID',
          message: 'expired token from /private/session.sqlite',
        })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderAt('/learn/session')

    expect(await screen.findByRole('heading', { name: '登录' })).toBeVisible()
    expect(window.location.pathname).toBe('/login')
    expect(screen.queryByText(/private\/session\.sqlite/)).not.toBeInTheDocument()
    expect(
      fetchMock.mock.calls.filter(([input]) => pathOf(input as RequestInfo | URL) === '/api/learning/session'),
    ).toHaveLength(1)
  })

  it('returns to login when saving a learning record gets a 401', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') return jsonResponse(200, session)
      if (path === '/api/learning/records') {
        return jsonResponse(401, {
          code: 'AUTHENTICATION_REQUIRED',
          message: 'cookie rejected by /private/session.sqlite',
        })
      }
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)
    const user = userEvent.setup()

    renderAt('/learn/session')
    await screen.findByRole('heading', { name: 'challenge' })
    await user.click(screen.getByRole('button', { name: '下一个单词' }))

    expect(await screen.findByRole('heading', { name: '登录' })).toBeVisible()
    expect(window.location.pathname).toBe('/login')
    expect(screen.queryByText(/private\/session\.sqlite/)).not.toBeInTheDocument()
  })

  it('shows inflection-form examples and same-root related words', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const path = pathOf(input)
      if (path === '/api/auth/me') return jsonResponse(200, { user: highSchoolUser })
      if (path === '/api/learning/session') return jsonResponse(200, session)
      return jsonResponse(404)
    })
    vi.stubGlobal('fetch', fetchMock)

    renderAt('/learn/session')
    await screen.findByRole('heading', { name: 'challenge' })

    // 词形变化区中，challenged 显示其专属例句
    const formsHeading = screen.getByRole('heading', { name: '词形变化' })
    const formsSection = formsHeading.closest('section')!
    expect(
      within(formsSection).getAllByText((_, element) =>
        element?.textContent === 'Being challenged in life is inevitable.',
      ).length,
    ).toBeGreaterThan(0)

    // 同根词区展示 challenger 及例句
    const relatedHeading = screen.getByRole('heading', { name: '同根词' })
    const relatedSection = relatedHeading.closest('section')!
    expect(within(relatedSection).getAllByText('challenger').length).toBeGreaterThan(0)
    expect(within(relatedSection).getByText('挑战者')).toBeVisible()
    expect(
      within(relatedSection).getAllByText((_, element) =>
        element?.textContent === 'The challenger stood ready.',
      ).length,
    ).toBeGreaterThan(0)

    // 近义词辨析区展示 task 与中文辨析
    const synonymHeading = screen.getByRole('heading', { name: '近义词辨析' })
    const synonymSection = synonymHeading.closest('section')!
    expect(within(synonymSection).getAllByText('task').length).toBeGreaterThan(0)
    expect(
      within(synonymSection).getByText('challenge 指具有难度的挑战；task 指一般的工作任务。'),
    ).toBeVisible()
  })
})
