import { IsIn } from 'class-validator'
import type { LearningStage } from '../auth/auth.types.js'

export const LEARNING_STAGES = ['elementary', 'middle', 'high'] as const

export class UpdateLearningStageDto {
  @IsIn(LEARNING_STAGES)
  stage!: LearningStage
}
