import nodemailer from 'nodemailer'
import type Mail from 'nodemailer/lib/mailer/index.js'
import type SMTPTransport from 'nodemailer/lib/smtp-transport/index.js'
import type { VerificationCodeSender } from '../app-options.js'
import { VERIFICATION_CODE_TTL_SECONDS } from './auth.constants.js'

type Environment = Record<string, string | undefined>
type MailTransport = Pick<Mail, 'sendMail'>
type TransportFactory = (options: SMTPTransport.Options) => MailTransport

const REQUIRED_KEYS = ['SMTP_HOST', 'SMTP_PORT', 'SMTP_SECURE', 'SMTP_USER', 'SMTP_PASSWORD', 'SMTP_FROM'] as const
const DEFAULT_VERIFY_SUBJECT = '高中英语学习验证码'

export function createSmtpVerificationCodeSender(
  environment: Environment,
  transportFactory: TransportFactory = (options) => nodemailer.createTransport(options),
): VerificationCodeSender | undefined {
  if (REQUIRED_KEYS.every((key) => !environment[key])) {
    return undefined
  }

  const missingKeys = REQUIRED_KEYS.filter((key) => !environment[key])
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
  const requireTls = environment.SMTP_REQUIRE_TLS
  if (requireTls !== undefined && !['true', 'false'].includes(requireTls)) {
    throw new Error('SMTP_REQUIRE_TLS must be true or false')
  }

  const from = environment.SMTP_FROM!
  const subject = environment.SMTP_VERIFY_SUBJECT?.trim() || DEFAULT_VERIFY_SUBJECT
  const transportOptions: SMTPTransport.Options = {
    host: environment.SMTP_HOST!,
    port,
    secure: environment.SMTP_SECURE === 'true',
    auth: { user: environment.SMTP_USER!, pass: environment.SMTP_PASSWORD! },
  }
  // Only set requireTLS when explicitly enabled; keeps the default transport options
  // shape stable for callers/tests that don't configure it.
  if (requireTls === 'true') {
    transportOptions.requireTLS = true
  }
  const transport = transportFactory(transportOptions)

  return async (email, code) => {
    await transport.sendMail({
      from,
      to: email,
      subject,
      text: `您的验证码是 ${code}，${Math.floor(VERIFICATION_CODE_TTL_SECONDS / 60)} 分钟内有效。`,
    })
  }
}
