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
      text: expect.stringContaining('123456'),
    }))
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
