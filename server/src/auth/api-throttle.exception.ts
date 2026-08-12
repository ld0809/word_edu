import { ArgumentsHost, Catch, ExceptionFilter, HttpException, HttpStatus } from '@nestjs/common'
import type { Response } from 'express'

export class ApiThrottleException extends HttpException {
  constructor(code: string, message: string, readonly retryAfterSeconds: number) {
    super({ code, message, retryAfterSeconds }, HttpStatus.TOO_MANY_REQUESTS)
  }
}

@Catch(ApiThrottleException)
export class ApiThrottleExceptionFilter implements ExceptionFilter<ApiThrottleException> {
  catch(exception: ApiThrottleException, host: ArgumentsHost) {
    const response = host.switchToHttp().getResponse<Response>()
    response
      .setHeader('Retry-After', String(exception.retryAfterSeconds))
      .status(exception.getStatus())
      .json(exception.getResponse())
  }
}

export function throwThrottleError(code: string, message: string, retryAfterSeconds: number): never {
  throw new ApiThrottleException(code, message, Math.max(1, Math.ceil(retryAfterSeconds)))
}
