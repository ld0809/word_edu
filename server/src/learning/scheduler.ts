export interface LearningHistory {
  wordId: string
  learningCount: number
  lastLearnedAt: Date
}

export interface UnlearnedWord {
  wordId: string
  unitId: string
  displayOrder: number
}

export interface ScheduledItem {
  wordId: string
  kind: 'review' | 'new'
}

interface SelectLearningItemsInput {
  history: LearningHistory[]
  unlearned: UnlearnedWord[]
  now: Date
  /** Hard ceiling for review + new combined. Session may be shorter. */
  limit: number
  /** Cap due reviews. Defaults to `limit`. */
  maxReviews?: number
  /** Cap new words. Defaults to remaining slots under `limit`. */
  maxNewWords?: number
  random: () => number
}

const DAY_MS = 24 * 60 * 60 * 1_000
const REVIEW_INTERVAL_DAYS = [1, 3, 7, 14, 30] as const

export const SESSION_WORD_LIMIT = 35
export const SESSION_REVIEW_LIMIT = 30
export const SESSION_NEW_LIMIT = 10

export function calculateDueAt(lastLearnedAt: Date, learningCount: number): Date {
  const intervalIndex = Math.min(Math.max(learningCount, 1), REVIEW_INTERVAL_DAYS.length) - 1
  return new Date(lastLearnedAt.getTime() + REVIEW_INTERVAL_DAYS[intervalIndex] * DAY_MS)
}

export function selectLearningItems({
  history,
  unlearned,
  now,
  limit,
  maxReviews = limit,
  maxNewWords,
  random,
}: SelectLearningItemsInput): ScheduledItem[] {
  if (limit <= 0) {
    return []
  }

  const reviewCap = Math.max(0, Math.min(limit, maxReviews))
  const reviews = history
    .map((item) => ({ ...item, dueAt: calculateDueAt(item.lastLearnedAt, item.learningCount) }))
    .filter((item) => item.dueAt <= now)
    .sort((left, right) => {
      const byDueAt = left.dueAt.getTime() - right.dueAt.getTime()
      return byDueAt === 0 ? left.wordId.localeCompare(right.wordId) : byDueAt
    })
    .slice(0, reviewCap)
    .map(({ wordId }) => ({ wordId, kind: 'review' as const }))

  const remainingSlots = limit - reviews.length
  const newCap =
    maxNewWords === undefined
      ? remainingSlots
      : Math.max(0, Math.min(remainingSlots, maxNewWords))
  if (newCap === 0 || unlearned.length === 0) {
    return reviews
  }

  const unitIds = [...new Set(unlearned.map((item) => item.unitId))].sort()
  const boundedRandom = Math.min(Math.max(random(), 0), 0.9999999999999999)
  const selectedUnitId = unitIds[Math.floor(boundedRandom * unitIds.length)]
  const newItems = unlearned
    .filter((item) => item.unitId === selectedUnitId)
    .sort((left, right) => left.displayOrder - right.displayOrder || left.wordId.localeCompare(right.wordId))
    .slice(0, newCap)
    .map(({ wordId }) => ({ wordId, kind: 'new' as const }))

  return [...reviews, ...newItems]
}
