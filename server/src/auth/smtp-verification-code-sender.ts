import nodemailer from 'nodemailer'
import type Mail from 'nodemailer/lib/mailer/index.js'
import type SMTPTransport from 'nodemailer/lib/smtp-transport/index.js'
import type { VerificationCodeSender } from '../app-options.js'
import { VERIFICATION_CODE_TTL_SECONDS } from './auth.constants.js'

type Environment = Record<string, string | undefined>
type MailTransport = Pick<Mail, 'sendMail'>
type TransportFactory = (options: SMTPTransport.Options) => MailTransport

export function createSmtpVerificationCodeSender(
  environment: Environment,
  transportFactory: TransportFactory = (options) => nodemailer.createTransport(options),
): VerificationCodeSender | undefined {
  const keys = ['SMTP_HOST', 'SMTP_PORT', 'SMTP_SECURE', 'SMTP_USER', 'SMTP_PASSWORD', 'SMTP_FROM'] as const
  if (keys.every((key) => !environment[key])) {
    return undefined
  }

  const missingKeys = keys.filter((key) => !environment[key])
  if (missingKeys.length > 0) {
    throw new Error(`Incomplete SMTP configuration: missing ${missingKeys.join(', ')}`)
  }
  const port = Number(environment.SMTP_PORT)
  if (!Number.isInteger(port) || port < 1 || port > 65_535) {
    throw new Error('SMTP_PORT must be an integer between 1 and 65535')
  }
  if (!['true', 'false'].includes(environment.SMTP_SECURE!)) {
    throw new Error('SMTP_SECURE must be true or false')
  }

  const from = environment.SMTP_FROM!
  const transport = transportFactory({
    host: environment.SMTP_HOST!,
    port,
    secure: environment.SMTP_SECURE === 'true',
    auth: { user: environment.SMTP_USER!, pass: environment.SMTP_PASSWORD! },
  })

  return async (email, code) => {
    await transport.sendMail({
      from,
      to: email,
      subject: '高中英语学习验证码',
      text: `您的验证码是 ${code}，${Math.floor(VERIFICATION_CODE_TTL_SECONDS / 60)} 分钟内有效。`,
    })
  }
}
