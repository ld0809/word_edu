import { ValidationPipe, type INestApplication } from '@nestjs/common'
import cookieParser from 'cookie-parser'
import { ApiThrottleExceptionFilter } from './auth/api-throttle.exception.js'

export function configureApp(app: INestApplication, environment: Record<string, string | undefined> = process.env) {
  configureTrustedProxy(app, environment)
  app.setGlobalPrefix('api')
  app.use(cookieParser())
  app.useGlobalFilters(new ApiThrottleExceptionFilter())
  app.useGlobalPipes(
    new ValidationPipe({
      transform: true,
      whitelist: true,
      forbidNonWhitelisted: true,
    }),
  )
  app.enableCors({
    origin: environment.FRONTEND_ORIGIN ?? 'http://localhost:5173',
    credentials: true,
  })
  return app
}

function configureTrustedProxy(app: INestApplication, environment: Record<string, string | undefined>) {
  const configuredHops = environment.TRUST_PROXY_HOPS
  const trustProxyHops = configuredHops === undefined ? 0 : Number(configuredHops)
  if (!Number.isInteger(trustProxyHops) || trustProxyHops < 0 || trustProxyHops > 5) {
    throw new Error('TRUST_PROXY_HOPS must be an integer between 0 and 5')
  }
  app.getHttpAdapter().getInstance().set('trust proxy', trustProxyHops)
}
