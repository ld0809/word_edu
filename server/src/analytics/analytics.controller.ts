import { Body, Controller, Get, Headers, HttpException, HttpStatus, Inject, Post, Req, UseGuards } from '@nestjs/common'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'
import { AuthGuard } from '../auth/auth.guard.js'
import type { AuthenticatedRequest } from '../auth/auth.types.js'
import { DatabaseService } from '../database/database.service.js'
import { IsIn, IsObject, IsOptional, IsString, MaxLength } from 'class-validator'
import { AnalyticsService, EVENT_TYPES, type EventType } from './analytics.service.js'

export class CreateClientEventDto {
  @IsIn(EVENT_TYPES)
  type!: EventType

  @IsOptional()
  @IsString()
  @MaxLength(128)
  wordId?: string | null

  @IsOptional()
  @IsObject()
  data?: Record<string, unknown>
}

@Controller()
export class AnalyticsController {
  constructor(
    @Inject(AnalyticsService) private readonly analytics: AnalyticsService,
    @Inject(DatabaseService) private readonly databases: DatabaseService,
    @Inject(APP_OPTIONS) private readonly options: AppOptions,
  ) {}

  /** Client-side events (currently self_test_toggled); other types are server-side only. */
  @Post('events')
  @UseGuards(AuthGuard)
  createClientEvent(@Req() request: AuthenticatedRequest, @Body() body: CreateClientEventDto) {
    if (body.type !== 'self_test_toggled') {
      throw new HttpException(
        { code: 'EVENT_TYPE_NOT_CLIENT_REPORTABLE', message: '该事件仅支持服务端埋点' },
        HttpStatus.UNPROCESSABLE_ENTITY,
      )
    }
    this.analytics.track(body.type, request.user.id, {
      wordId: body.wordId ?? null,
      enabled: Boolean(body.data?.enabled),
    })
    return { recorded: true }
  }

  /** Aggregated dashboard data; protected by ADMIN_TOKEN (or non-production fallback). */
  @Get('admin/stats')
  stats(@Headers('x-admin-token') token: string | undefined) {
    const adminToken = this.options.adminToken
    if (adminToken) {
      if (token !== adminToken) {
        throw new HttpException(
          { code: 'ADMIN_TOKEN_INVALID', message: '管理令牌无效' },
          HttpStatus.UNAUTHORIZED,
        )
      }
    } else if (this.options.nodeEnv === 'production') {
      throw new HttpException(
        { code: 'ADMIN_TOKEN_NOT_CONFIGURED', message: '生产环境需配置 ADMIN_TOKEN' },
        HttpStatus.SERVICE_UNAVAILABLE,
      )
    }
    return this.analytics.stats()
  }
}
