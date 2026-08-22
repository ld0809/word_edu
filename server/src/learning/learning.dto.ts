import { Type } from 'class-transformer'
import {
  ArrayMaxSize,
  ArrayMinSize,
  IsArray,
  IsIn,
  IsNumber,
  IsObject,
  IsOptional,
  IsString,
  MaxLength,
  ValidateNested,
} from 'class-validator'

export const WORD_FEEDBACK_ISSUE_TYPES = [
  'image_mismatch',
  'definition_incomplete',
  'forms_incomplete',
  'example_error',
] as const

export type WordFeedbackIssueType = (typeof WORD_FEEDBACK_ISSUE_TYPES)[number]

export const WORD_FEEDBACK_STATUSES = ['open', 'resolved'] as const

export type WordFeedbackStatus = (typeof WORD_FEEDBACK_STATUSES)[number]

export class CreateLearningRecordDto {
  @IsString()
  sessionId!: string

  @IsString()
  wordId!: string

  @IsOptional()
  @IsNumber()
  score?: number | null

  @IsOptional()
  @IsObject()
  processData?: Record<string, unknown> | null
}

export class CreateWordFeedbackItemDto {
  @IsIn(WORD_FEEDBACK_ISSUE_TYPES)
  issueType!: WordFeedbackIssueType

  @IsOptional()
  @IsString()
  @MaxLength(500)
  note?: string | null
}

export class CreateWordFeedbackDto {
  @IsString()
  wordId!: string

  @IsOptional()
  @IsString()
  sessionId?: string | null

  @IsArray()
  @ArrayMinSize(1)
  @ArrayMaxSize(WORD_FEEDBACK_ISSUE_TYPES.length)
  @ValidateNested({ each: true })
  @Type(() => CreateWordFeedbackItemDto)
  items!: CreateWordFeedbackItemDto[]
}

export class SetCurrentTextbookDto {
  @IsString()
  @MaxLength(100)
  textbookId!: string
}

export class ListWordFeedbackQueryDto {
  @IsOptional()
  @IsIn(WORD_FEEDBACK_ISSUE_TYPES)
  issueType?: WordFeedbackIssueType

  @IsOptional()
  @IsIn(WORD_FEEDBACK_STATUSES)
  status?: WordFeedbackStatus

  @IsOptional()
  @IsString()
  wordId?: string
}
