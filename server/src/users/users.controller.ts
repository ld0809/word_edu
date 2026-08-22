import { Body, Controller, Inject, Patch, Req, UseGuards } from '@nestjs/common'
import { AnalyticsService } from '../analytics/analytics.service.js'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'
import { AuthGuard } from '../auth/auth.guard.js'
import { throwApiError } from '../auth/auth.service.js'
import type { AuthenticatedRequest } from '../auth/auth.types.js'
import { DatabaseService } from '../database/database.service.js'
import { UpdateLearningStageDto } from './users.dto.js'

@Controller('users/me')
@UseGuards(AuthGuard)
export class UsersController {
  constructor(
    @Inject(DatabaseService) private readonly databases: DatabaseService,
    @Inject(APP_OPTIONS) private readonly options: AppOptions,
    @Inject(AnalyticsService) private readonly analytics: AnalyticsService,
  ) {}

  @Patch('stage')
  updateStage(@Req() request: AuthenticatedRequest, @Body() body: UpdateLearningStageDto) {
    if (body.stage !== 'high') {
      throwApiError(422, 'STAGE_NOT_SUPPORTED', '当前仅支持高中阶段学习', {
        supportedStages: ['high'],
      })
    }
    this.databases.learning
      .prepare('UPDATE users SET learning_stage = ?, updated_at = ? WHERE id = ?')
      .run(body.stage, this.options.now().toISOString(), request.user.id)
    this.analytics.track('stage_selected', request.user.id, { stage: body.stage })
    return { user: { ...request.user, learningStage: body.stage } }
  }
}
