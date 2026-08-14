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
    origin: resolveCorsOrigin(environment),
    credentials: true,
  })
  return app
}

function resolveCorsOrigin(environment: Record<string, string | undefined>) {
  const configured = environment.FRONTEND_ORIGIN?.trim()
  const nodeEnv = environment.NODE_ENV ?? 'development'

  // Production: exact configured origin only (required for credentialed cookies).
  if (nodeEnv === 'production') {
    return configured && configured.length > 0 ? configured : 'http://localhost:5173'
  }

  // Development: allow localhost and private LAN frontends (e.g. http://172.28.1.188:5173).
  // `origin: true` reflects the request Origin so credentialed CORS works over LAN IP.
  if (!configured || configured === '*') {
    return true
  }

  const allowed = new Set(
    configured
      .split(',')
      .map((value) => value.trim())
      .filter(Boolean),
  )
  allowed.add('http://localhost:5173')
  allowed.add('http://127.0.0.1:5173')

  return (origin: string | undefined, callback: (error: Error | null, allow?: boolean | string) => void) => {
    if (!origin || allowed.has(origin) || isPrivateLanDevOrigin(origin)) {
      callback(null, true)
      return
    }
    callback(null, false)
  }
}

function isPrivateLanDevOrigin(origin: string): boolean {
  try {
    const url = new URL(origin)
    if (url.protocol !== 'http:' && url.protocol !== 'https:') return false
    const host = url.hostname
    if (host === 'localhost' || host === '127.0.0.1') return true
    // 10.0.0.0/8
    if (/^10\.\d{1,3}\.\d{1,3}\.\d{1,3}$/.test(host)) return true
    // 192.168.0.0/16
    if (/^192\.168\.\d{1,3}\.\d{1,3}$/.test(host)) return true
    // 172.16.0.0 – 172.31.255.255
    const match = /^172\.(\d{1,3})\.\d{1,3}\.\d{1,3}$/.exec(host)
    if (match) {
      const second = Number(match[1])
      return second >= 16 && second <= 31
    }
    return false
  } catch {
    return false
  }
}

function configureTrustedProxy(app: INestApplication, environment: Record<string, string | undefined>) {
  const configuredHops = environment.TRUST_PROXY_HOPS
  const trustProxyHops = configuredHops === undefined ? 0 : Number(configuredHops)
  if (!Number.isInteger(trustProxyHops) || trustProxyHops < 0 || trustProxyHops > 5) {
    throw new Error('TRUST_PROXY_HOPS must be an integer between 0 and 5')
  }
  app.getHttpAdapter().getInstance().set('trust proxy', trustProxyHops)
}
