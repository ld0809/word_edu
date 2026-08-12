import type { Request } from 'express'
import { SESSION_COOKIE_NAME } from './auth.constants.js'

export function readSessionToken(request: Request): string | undefined {
  const parsed = request.cookies as Record<string, string> | undefined
  if (parsed?.[SESSION_COOKIE_NAME]) {
    return parsed[SESSION_COOKIE_NAME]
  }
  const rawCookie = request.headers.cookie
  return rawCookie
    ?.split(';')
    .map((value) => value.trim().split('='))
    .find(([name]) => name === SESSION_COOKIE_NAME)?.[1]
}
