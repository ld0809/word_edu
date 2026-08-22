import { ApiError } from '../api/client'

/** 学完当前册后服务端返回 NO_WORDS_AVAILABLE 且带下一册信息，前端引导切换。 */
export interface NoWordsDetails {
  textbookId?: string
  textbookLabel?: string
  nextTextbookId?: string | null
  nextTextbookLabel?: string | null
}

/** 从 NO_WORDS_AVAILABLE 错误中提取下一册引导信息（无则为 null）。 */
export function extractNoWordsDetails(error: unknown): NoWordsDetails | null {
  if (!(error instanceof ApiError) || error.code !== 'NO_WORDS_AVAILABLE') return null
  return error.details as NoWordsDetails
}
