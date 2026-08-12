import { CanActivate, ExecutionContext, Inject, Injectable } from '@nestjs/common'
import type { AuthenticatedRequest } from './auth.types.js'
import { AuthService } from './auth.service.js'
import { readSessionToken } from './session-token.js'

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(@Inject(AuthService) private readonly authService: AuthService) {}

  canActivate(context: ExecutionContext): boolean {
    const request = context.switchToHttp().getRequest<AuthenticatedRequest>()
    request.user = this.authService.authenticate(readSessionToken(request))
    return true
  }
}
