import { Inject, Injectable } from '@nestjs/common'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'
import { DatabaseService } from '../database/database.service.js'

export const EVENT_TYPES = [
  'register',
  'login',
  'stage_selected',
  'session_start',
  'session_complete',
  'word_recorded',
  'feedback_submitted',
  'self_test_toggled',
] as const

export type EventType = (typeof EVENT_TYPES)[number]

const DAY_MS = 24 * 60 * 60 * 1_000
const ACTIVE_EVENT_TYPES = ['session_start', 'word_recorded', 'session_complete']

@Injectable()
export class AnalyticsService {
  constructor(
    @Inject(DatabaseService) private readonly databases: DatabaseService,
    @Inject(APP_OPTIONS) private readonly options: AppOptions,
  ) {}

  /**
   * Persist one analytics event. Never throws: tracking must not break the
   * main request flow (acceptance criterion for the M1 events table).
   */
  track(type: EventType, userId: string | null = null, data: Record<string, unknown> = {}) {
    try {
      this.databases.learning
        .prepare(
          `INSERT INTO events (user_id, event_type, event_data, created_at)
           VALUES (?, ?, ?, ?)`,
        )
        .run(
          userId,
          type,
          JSON.stringify(data),
          this.options.now().toISOString(),
        )
    } catch {
      // Swallow analytics failures on purpose.
    }
  }

  /** Aggregated dashboard payload for /api/admin/stats. */
  stats() {
    const now = this.options.now()
    return {
      updatedAt: now.toISOString(),
      kpi: {
        dau: this.countActiveUsers(now.getTime() - DAY_MS, now),
        wau: this.countActiveUsers(now.getTime() - 7 * DAY_MS, now),
        mau: this.countActiveUsers(now.getTime() - 30 * DAY_MS, now),
        sessionCompletionRate: this.sessionCompletionRate(),
      },
      dauTrend: this.dauTrend(now, 14),
      funnel: this.funnel(),
      textbookDistribution: this.textbookDistribution(),
      feedbackByType: this.feedbackByType(),
      retention: this.retention(now),
    }
  }

  private countActiveUsers(from: Date | number, to: Date): number {
    const fromIso = new Date(from).toISOString()
    const placeholders = ACTIVE_EVENT_TYPES.map(() => '?').join(', ')
    const row = this.databases.learning
      .prepare(
        `SELECT COUNT(DISTINCT user_id) AS n
         FROM events
         WHERE user_id IS NOT NULL
           AND event_type IN (${placeholders})
           AND created_at >= ? AND created_at <= ?`,
      )
      .get(...ACTIVE_EVENT_TYPES, fromIso, to.toISOString()) as { n: number }
    return row.n
  }

  private dauTrend(now: Date, days: number) {
    const placeholders = ACTIVE_EVENT_TYPES.map(() => '?').join(', ')
    const rows = this.databases.learning
      .prepare(
        `SELECT substr(created_at, 1, 10) AS day, COUNT(DISTINCT user_id) AS count
         FROM events
         WHERE user_id IS NOT NULL
           AND event_type IN (${placeholders})
           AND created_at >= ?
         GROUP BY day`,
      )
      .all(...ACTIVE_EVENT_TYPES, new Date(now.getTime() - days * DAY_MS).toISOString()) as Array<{
      day: string
      count: number
    }>
    const byDay = new Map(rows.map((row) => [row.day, row.count]))
    const trend: Array<{ date: string; count: number }> = []
    for (let offset = days - 1; offset >= 0; offset -= 1) {
      const date = new Date(now.getTime() - offset * DAY_MS).toISOString().slice(0, 10)
      trend.push({ date, count: byDay.get(date) ?? 0 })
    }
    return trend
  }

  /** register → stage_selected → session_start → session_complete funnel (all time). */
  private funnel() {
    const stage = this.countDistinctUsers('stage_selected')
    const started = this.countDistinctUsers('session_start')
    const completed = this.countDistinctUsers('session_complete')
    const registered = (
      this.databases.learning.prepare('SELECT COUNT(*) AS n FROM users').get() as { n: number }
    ).n
    return {
      registered,
      stageSelected: stage,
      firstSessionStarted: started,
      firstSessionCompleted: completed,
    }
  }

  private countDistinctUsers(type: EventType): number {
    const row = this.databases.learning
      .prepare(
        `SELECT COUNT(DISTINCT user_id) AS n FROM events
         WHERE event_type = ? AND user_id IS NOT NULL`,
      )
      .get(type) as { n: number }
    return row.n
  }

  private sessionCompletionRate(): number | null {
    const row = this.databases.learning
      .prepare(
        `SELECT COUNT(*) AS total,
            SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed
         FROM learning_sessions`,
      )
      .get() as { total: number; completed: number | null }
    if (!row.total || row.completed == null) return null
    return Math.round((row.completed / row.total) * 100)
  }

  private textbookDistribution() {
    const rows = this.databases.learning
      .prepare(
        `SELECT current_textbook_id AS textbook_id, COUNT(*) AS learners
         FROM users
         WHERE current_textbook_id IS NOT NULL
         GROUP BY current_textbook_id`,
      )
      .all() as Array<{ textbook_id: string; learners: number }>
    return rows
      .map((row) => ({ ...row, learners: row.learners }))
      .sort((left, right) => right.learners - left.learners)
  }

  private feedbackByType() {
    const rows = this.databases.learning
      .prepare(
        `SELECT issue_type, status, COUNT(*) AS count
         FROM word_feedback
         GROUP BY issue_type, status`,
      )
      .all() as Array<{ issue_type: string; status: string; count: number }>
    const byType = new Map<string, { issueType: string; open: number; resolved: number }>()
    for (const row of rows) {
      const entry =
        byType.get(row.issue_type) ?? { issueType: row.issue_type, open: 0, resolved: 0 }
      if (row.status === 'open') entry.open += row.count
      else entry.resolved += row.count
      byType.set(row.issue_type, entry)
    }
    return [...byType.values()].sort((left, right) => right.open + right.resolved - (left.open + left.resolved))
  }

  /** Day 1/3/7/14/30 retention by registration cohort (ISO week). */
  private retention(now: Date) {
    const users = this.databases.learning
      .prepare(
        `SELECT id, substr(created_at, 1, 10) AS registered_on
         FROM users
         WHERE created_at >= ?`,
      )
      .all(new Date(now.getTime() - 60 * DAY_MS).toISOString()) as Array<{
      id: string
      registered_on: string
    }>
    if (users.length === 0) return []

    const activityDays = this.databases.learning
      .prepare(
        `SELECT DISTINCT user_id, substr(created_at, 1, 10) AS day
         FROM events
         WHERE user_id IS NOT NULL AND event_type IN ('session_start', 'word_recorded', 'session_complete')`,
      )
      .all() as Array<{ user_id: string; day: string }>

    const daysByUser = new Map<string, Set<string>>()
    for (const row of activityDays) {
      const set = daysByUser.get(row.user_id) ?? new Set<string>()
      set.add(row.day)
      daysByUser.set(row.user_id, set)
    }

    const cohortBuckets = new Map<string, { size: number; retained: number[] }>()
    for (const user of users) {
      const cohort = isoWeekLabel(user.registered_on)
      const bucket = cohortBuckets.get(cohort) ?? { size: 0, retained: [0, 0, 0, 0, 0] }
      bucket.size += 1
      const days = daysByUser.get(user.id)
      if (days) {
        for (const day of days) {
          const diff = dayNumber(day) - dayNumber(user.registered_on)
          const index = RETENTION_OFFSETS.indexOf(diff)
          if (index >= 0) bucket.retained[index] += 1
        }
      }
      cohortBuckets.set(cohort, bucket)
    }

    return [...cohortBuckets.entries()]
      .map(([cohort, bucket]) => ({
        cohort,
        size: bucket.size,
        d1: bucket.retained[0],
        d3: bucket.retained[1],
        d7: bucket.retained[2],
        d14: bucket.retained[3],
        d30: bucket.retained[4],
      }))
      .sort((left, right) => right.cohort.localeCompare(left.cohort))
      .slice(0, 8)
  }
}

const RETENTION_OFFSETS = [1, 3, 7, 14, 30]

function dayNumber(yyyyMmDd: string): number {
  return Math.floor(Date.parse(`${yyyyMmDd}T00:00:00Z`) / DAY_MS)
}

/** e.g. 2026-08-18 → "W34" (ISO week number label). */
function isoWeekLabel(yyyyMmDd: string): string {
  const date = new Date(`${yyyyMmDd}T00:00:00Z`)
  const day = date.getUTCDay() || 7
  date.setUTCDate(date.getUTCDate() + 4 - day)
  const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1))
  const week = Math.ceil(((date.getTime() - yearStart.getTime()) / DAY_MS + 1) / 7)
  return `W${week}`
}
