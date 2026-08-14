import { describe, expect, it, vi } from 'vitest'
import { createSmtpVerificationCodeSender } from '../src/auth/smtp-verification-code-sender.js'

describe('SMTP verification code sender', () => {
  it('creates a sender from complete SMTP environment values', async () => {
    const sendMail = vi.fn().mockResolvedValue({ messageId: 'message-1' })
    const transportFactory = vi.fn().mockReturnValue({ sendMail })
    const sender = createSmtpVerificationCodeSender(
      {
        SMTP_HOST: 'smtp.example.com',
        SMTP_PORT: '465',
        SMTP_SECURE: 'true',
        SMTP_USER: 'mailer@example.com',
        SMTP_PASSWORD: 'secret',
        SMTP_FROM: 'English App <mailer@example.com>',
      },
      transportFactory,
    )

    await sender?.('student@example.com', '123456')

    expect(transportFactory).toHaveBeenCalledWith({
      host: 'smtp.example.com',
      port: 465,
      secure: true,
      auth: { user: 'mailer@example.com', pass: 'secret' },
    })
    expect(sendMail).toHaveBeenCalledWith(expect.objectContaining({
      from: 'English App <mailer@example.com>',
      to: 'student@example.com',
      subject: '高中英语学习验证码',
      text: expect.stringContaining('123456'),
    }))
  })

  it('uses SMTP_VERIFY_SUBJECT as the email subject when configured', async () => {
    const sendMail = vi.fn().mockResolvedValue({ messageId: 'message-1' })
    const transportFactory = vi.fn().mockReturnValue({ sendMail })
    const sender = createSmtpVerificationCodeSender(
      {
        SMTP_HOST: 'smtp.example.com',
        SMTP_PORT: '465',
        SMTP_SECURE: 'true',
        SMTP_USER: 'mailer@example.com',
        SMTP_PASSWORD: 'secret',
        SMTP_FROM: 'English App <mailer@example.com>',
        SMTP_VERIFY_SUBJECT: '【AI待办】邮箱验证码',
      },
      transportFactory,
    )

    await sender?.('student@example.com', '123456')

    expect(sendMail).toHaveBeenCalledWith(expect.objectContaining({
      subject: '【AI待办】邮箱验证码',
    }))
  })

  it('enables requireTLS on the transport when SMTP_REQUIRE_TLS is true', async () => {
    const sendMail = vi.fn().mockResolvedValue({ messageId: 'message-1' })
    const transportFactory = vi.fn().mockReturnValue({ sendMail })
    createSmtpVerificationCodeSender(
      {
        SMTP_HOST: 'smtp.example.com',
        SMTP_PORT: '587',
        SMTP_SECURE: 'false',
        SMTP_REQUIRE_TLS: 'true',
        SMTP_USER: 'mailer@example.com',
        SMTP_PASSWORD: 'secret',
        SMTP_FROM: 'English App <mailer@example.com>',
      },
      transportFactory,
    )

    expect(transportFactory).toHaveBeenCalledWith(expect.objectContaining({
      requireTLS: true,
    }))
  })

  it('rejects an invalid SMTP_REQUIRE_TLS value', () => {
    expect(() =>
      createSmtpVerificationCodeSender(
        {
          SMTP_HOST: 'smtp.example.com',
          SMTP_PORT: '465',
          SMTP_SECURE: 'true',
          SMTP_REQUIRE_TLS: 'yes',
          SMTP_USER: 'mailer@example.com',
          SMTP_PASSWORD: 'secret',
          SMTP_FROM: 'English App <mailer@example.com>',
        },
        vi.fn(),
      ),
    ).toThrow(/SMTP_REQUIRE_TLS must be true or false/)
  })

  it('returns no sender when SMTP is not configured', () => {
    expect(createSmtpVerificationCodeSender({}, vi.fn())).toBeUndefined()
  })

  it('fails fast when SMTP configuration is only partially supplied', () => {
    expect(() => createSmtpVerificationCodeSender({ SMTP_HOST: 'smtp.example.com' }, vi.fn())).toThrow(
      /Incomplete SMTP configuration/,
    )
  })
})
