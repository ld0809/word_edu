import { Body, Controller, Get, HttpCode, Inject, Post, Req, Res, UseGuards } from '@nestjs/common'
import type { Request, Response } from 'express'
import { AuthGuard } from './auth.guard.js'
import { LoginDto, RegisterDto, VerificationCodeDto } from './auth.dto.js'
import { AuthService } from './auth.service.js'
import type { AuthenticatedRequest } from './auth.types.js'
import { getClientIp } from './client-ip.js'
import { readSessionToken } from './session-token.js'

@Controller('auth')
export class AuthController {
  constructor(@Inject(AuthService) private readonly authService: AuthService) {}

  @Post('verification-codes')
  requestVerificationCode(@Body() body: VerificationCodeDto, @Req() request: Request) {
    return this.authService.requestVerificationCode(body.email, getClientIp(request))
  }

  @Post('register')
  async register(@Body() body: RegisterDto, @Res({ passthrough: true }) response: Response) {
    const { user, sessionCookie } = await this.authService.register(
      body.email,
      body.password,
      body.verificationCode,
    )
    response.cookie(sessionCookie.name, sessionCookie.value, sessionCookie.options)
    return { user }
  }

  @Post('login')
  async login(
    @Body() body: LoginDto,
    @Req() request: Request,
    @Res({ passthrough: true }) response: Response,
  ) {
    const { user, sessionCookie } = await this.authService.login(
      body.email,
      body.password,
      getClientIp(request),
    )
    response.cookie(sessionCookie.name, sessionCookie.value, sessionCookie.options)
    return { user }
  }

  @Post('logout')
  @HttpCode(204)
  logout(@Req() request: Request, @Res({ passthrough: true }) response: Response) {
    const clearCookie = this.authService.logout(readSessionToken(request))
    response.clearCookie(clearCookie.name, clearCookie.options)
  }

  @Get('me')
  @UseGuards(AuthGuard)
  me(@Req() request: AuthenticatedRequest) {
    return { user: request.user }
  }
}
