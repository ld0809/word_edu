import { describe, expect, it } from 'vitest'
import {
  calculateDueAt,
  selectLearningItems,
  type LearningHistory,
  type UnlearnedWord,
} from '../src/learning/scheduler.js'

const DAY_MS = 24 * 60 * 60 * 1_000

describe('learning scheduler', () => {
  it.each([
    [1, 1],
    [2, 3],
    [3, 7],
    [4, 14],
    [5, 30],
    [12, 30],
  ])('uses the expected interval after %i learning events', (learningCount, days) => {
    const lastLearnedAt = new Date('2026-08-01T00:00:00.000Z')

    expect(calculateDueAt(lastLearnedAt, learningCount)).toEqual(
      new Date(lastLearnedAt.getTime() + days * DAY_MS),
    )
  })

  it('puts all due reviews before new words and excludes reviews that are not due', () => {
    const now = new Date('2026-08-09T00:00:00.000Z')
    const history: LearningHistory[] = [
      { wordId: 'review-late', learningCount: 1, lastLearnedAt: new Date('2026-08-07T00:00:00.000Z') },
      { wordId: 'review-first', learningCount: 3, lastLearnedAt: new Date('2026-07-20T00:00:00.000Z') },
      { wordId: 'not-due', learningCount: 5, lastLearnedAt: new Date('2026-08-01T00:00:00.000Z') },
    ]
    const unlearned: UnlearnedWord[] = [
      { wordId: 'unit-a-1', unitId: 'unit-a', displayOrder: 1 },
      { wordId: 'unit-b-1', unitId: 'unit-b', displayOrder: 1 },
      { wordId: 'unit-b-2', unitId: 'unit-b', displayOrder: 2 },
    ]

    const result = selectLearningItems({ history, unlearned, now, limit: 4, random: () => 0.99 })

    expect(result).toEqual([
      { wordId: 'review-first', kind: 'review' },
      { wordId: 'review-late', kind: 'review' },
      { wordId: 'unit-b-1', kind: 'new' },
      { wordId: 'unit-b-2', kind: 'new' },
    ])
  })

  it('returns only the earliest due reviews when they fill the session', () => {
    const now = new Date('2026-08-09T00:00:00.000Z')
    const history: LearningHistory[] = Array.from({ length: 12 }, (_, index) => ({
      wordId: `review-${index}`,
      learningCount: 1,
      lastLearnedAt: new Date(now.getTime() - (13 - index) * DAY_MS),
    }))

    const result = selectLearningItems({ history, unlearned: [], now, limit: 10, random: () => 0 })

    expect(result).toHaveLength(10)
    expect(result.every((item) => item.kind === 'review')).toBe(true)
    expect(result.map((item) => item.wordId)).toEqual(history.slice(0, 10).map((item) => item.wordId))
  })

  it('caps reviews and new words independently without forcing the total to the ceiling', () => {
    const now = new Date('2026-08-09T00:00:00.000Z')
    const history: LearningHistory[] = Array.from({ length: 40 }, (_, index) => ({
      wordId: `review-${String(index).padStart(2, '0')}`,
      learningCount: 1,
      lastLearnedAt: new Date(now.getTime() - (50 - index) * DAY_MS),
    }))
    const unlearned: UnlearnedWord[] = Array.from({ length: 20 }, (_, index) => ({
      wordId: `unit-a-${index}`,
      unitId: 'unit-a',
      displayOrder: index + 1,
    }))

    const full = selectLearningItems({
      history,
      unlearned,
      now,
      limit: 35,
      maxReviews: 30,
      maxNewWords: 10,
      random: () => 0,
    })

    // 30 reviews leave only 5 slots under the 35 ceiling, so new words stop at 5.
    expect(full).toHaveLength(35)
    expect(full.filter((item) => item.kind === 'review')).toHaveLength(30)
    expect(full.filter((item) => item.kind === 'new')).toHaveLength(5)
    expect(full.slice(30).map((item) => item.wordId)).toEqual(
      unlearned.slice(0, 5).map((item) => item.wordId),
    )

    const fewReviews = selectLearningItems({
      history: history.slice(0, 5),
      unlearned,
      now,
      limit: 35,
      maxReviews: 30,
      maxNewWords: 10,
      random: () => 0,
    })
    expect(fewReviews.filter((item) => item.kind === 'review')).toHaveLength(5)
    expect(fewReviews.filter((item) => item.kind === 'new')).toHaveLength(10)
    expect(fewReviews).toHaveLength(15)
  })

  it('allows a short session when only a few reviews or new words are available', () => {
    const now = new Date('2026-08-09T00:00:00.000Z')
    const history: LearningHistory[] = [
      { wordId: 'review-1', learningCount: 1, lastLearnedAt: new Date('2026-08-01T00:00:00.000Z') },
      { wordId: 'review-2', learningCount: 1, lastLearnedAt: new Date('2026-08-02T00:00:00.000Z') },
    ]
    const unlearned: UnlearnedWord[] = [
      { wordId: 'unit-a-1', unitId: 'unit-a', displayOrder: 1 },
      { wordId: 'unit-a-2', unitId: 'unit-a', displayOrder: 2 },
      { wordId: 'unit-a-3', unitId: 'unit-a', displayOrder: 3 },
    ]

    const result = selectLearningItems({
      history,
      unlearned,
      now,
      limit: 35,
      maxReviews: 30,
      maxNewWords: 10,
      random: () => 0,
    })

    expect(result).toEqual([
      { wordId: 'review-1', kind: 'review' },
      { wordId: 'review-2', kind: 'review' },
      { wordId: 'unit-a-1', kind: 'new' },
      { wordId: 'unit-a-2', kind: 'new' },
      { wordId: 'unit-a-3', kind: 'new' },
    ])
  })
})
