import { describe, expect, it, vi } from 'vitest'
import { ApiError, api, getSafeErrorMessage } from './client'

describe('authentication rate-limit messages', () => {
  it.each([
    ['LOGIN_EMAIL_RATE_LIMITED', '该邮箱登录尝试次数过多，请稍后再试。'],
    ['LOGIN_IP_RATE_LIMITED', '当前网络登录尝试次数过多，请稍后再试。'],
    [
      'VERIFICATION_EMAIL_RATE_LIMITED',
      '该邮箱验证码发送过于频繁，请稍后再试。',
    ],
    [
      'VERIFICATION_IP_RATE_LIMITED',
      '当前网络验证码发送过于频繁，请稍后再试。',
    ],
  ])('maps %s without exposing server details', (code, expectedMessage) => {
    expect(getSafeErrorMessage(new ApiError(429, code), '操作失败。')).toBe(
      expectedMessage,
    )
  })
})

describe('learning session image normalization', () => {
  it('fills the local image fallback for legacy or empty image fields', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            sessionId: 'session-legacy',
            currentIndex: 0,
            reviewCount: 0,
            newCount: 1,
            items: [
              {
                position: 0,
                type: 'new',
                recorded: false,
                word: {
                  id: 'word-legacy',
                  lemma: 'campus',
                  unit: { id: 'unit-1', code: '1', title: 'Unit 1' },
                  ipa: null,
                  definitions: ['校园'],
                  imageUrl: '   ',
                  imageAlt: '',
                },
              },
            ],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      ),
    )

    const session = await api.getLearningSession()

    expect(session.items[0].word.imageUrl).toBe('/images/word-illustration.svg')
    expect(session.items[0].word.imageAlt).toBe('学习单词 campus 的插图')
  })
})
