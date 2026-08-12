import 'dotenv/config'
import { NestFactory } from '@nestjs/core'
import { AppModule } from './app.module.js'
import { configureApp } from './configure-app.js'
import { createSmtpVerificationCodeSender } from './auth/smtp-verification-code-sender.js'

async function bootstrap() {
  const app = await NestFactory.create(
    AppModule.register({ verificationCodeSender: createSmtpVerificationCodeSender(process.env) }),
  )
  configureApp(app)
  const port = Number(process.env.PORT ?? 3001)
  await app.listen(port)
}

void bootstrap()
