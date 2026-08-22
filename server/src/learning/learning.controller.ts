import { Body, Controller, Get, Inject, Patch, Post, Query, Req, UseGuards } from '@nestjs/common'
import { AuthGuard } from '../auth/auth.guard.js'
import type { AuthenticatedRequest } from '../auth/auth.types.js'
import {
  CreateLearningRecordDto,
  CreateWordFeedbackDto,
  ListWordFeedbackQueryDto,
  SetCurrentTextbookDto,
} from './learning.dto.js'
import { LearningService } from './learning.service.js'

@Controller('learning')
@UseGuards(AuthGuard)
export class LearningController {
  constructor(@Inject(LearningService) private readonly learningService: LearningService) {}

  @Get('textbooks')
  getTextbookOverview(@Req() request: AuthenticatedRequest) {
    return this.learningService.getTextbookOverview(request.user)
  }

  @Patch('textbooks/current')
  setCurrentTextbook(
    @Req() request: AuthenticatedRequest,
    @Body() body: SetCurrentTextbookDto,
  ) {
    return this.learningService.setCurrentTextbook(request.user, body)
  }

  @Get('session')
  getSession(@Req() request: AuthenticatedRequest) {
    return this.learningService.getOrCreateSession(request.user)
  }

  @Post('records')
  createRecord(@Req() request: AuthenticatedRequest, @Body() body: CreateLearningRecordDto) {
    return this.learningService.record(request.user, body)
  }

  @Post('feedback')
  createFeedback(@Req() request: AuthenticatedRequest, @Body() body: CreateWordFeedbackDto) {
    return this.learningService.createFeedback(request.user, body)
  }

  @Get('feedback')
  listFeedback(@Req() request: AuthenticatedRequest, @Query() query: ListWordFeedbackQueryDto) {
    return this.learningService.listFeedback(request.user, query)
  }
}
