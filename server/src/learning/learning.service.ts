import { randomUUID } from 'node:crypto'
import { Inject, Injectable } from '@nestjs/common'
import { AnalyticsService } from '../analytics/analytics.service.js'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'
import { throwApiError } from '../auth/auth.service.js'
import type { AuthenticatedUser } from '../auth/auth.types.js'
import { DatabaseService } from '../database/database.service.js'
import type {
  CreateLearningRecordDto,
  CreateWordFeedbackDto,
  ListWordFeedbackQueryDto,
  SetCurrentTextbookDto,
  WordFeedbackIssueType,
  WordFeedbackStatus,
} from './learning.dto.js'
import {
  SESSION_NEW_LIMIT,
  SESSION_REVIEW_LIMIT,
  SESSION_WORD_LIMIT,
  calculateDueAt,
  selectLearningItems,
  type LearningHistory,
  type UnlearnedWord,
} from './scheduler.js'
import {
  AVAILABLE_TEXTBOOK_ORDER,
  SUPPORTED_STAGES,
  isTextbookDeprecated,
  replaceDeprecatedTextbook,
  textbookBadge,
  textbookLabel,
  textbookOrderIndex,
  textbookStage,
} from './textbooks.js'
import { createWordImageUrlLoader } from './word-image-manifest.js'

interface LearningSessionRow {
  id: string
  user_id: string
  unit_id: string | null
  textbook_id: string | null
  status: 'active' | 'completed'
  current_index: number
}

interface SessionItemRow {
  id: string
  position: number
  word_id: string
  item_type: 'review' | 'new'
  recorded_at: string | null
  session_current_index?: number
  session_status?: 'active' | 'completed'
}

interface VocabularyWordRow {
  id: string
  lemma: string
  unit_id: string
  unit_code: string
  unit_title: string
  ipa: string | null
  audio_path: string | null
  image_url: string
  image_alt: string
}

interface HistoryRow {
  word_id: string
  learning_count: number
  last_learned_at: string
}

interface VocabularyCandidateRow {
  word_id: string
  unit_id: string
  display_order: number | null
}

interface TextbookRow {
  id: string
  title: string
}

interface TextbookWordCountRow {
  textbook_id: string
  count: number
}

interface HistoryTextbookRow {
  word_id: string
  textbook_id: string
  learning_count: number
  last_learned_at: string
}

interface VocabularySenseRow {
  id: number
  entry_id: string
  part_of_speech: string
  definition_zh: string
}

interface VocabularyExampleRow {
  id: number
  entry_id: string
  sense_id: number | null
  sentence: string
  translation_zh: string | null
  sentence_id: number
  translation_id: number | null
  owner: string | null
  license: string
  translation_owner: string | null
  translation_license: string | null
  source_url: string
  provider: string
}

const FORM_TYPES = [
  'comparative',
  'past_participle',
  'past_tense',
  'plural',
  'present_participle',
  'superlative',
  'third_person_singular',
] as const

const WORD_IMAGE_DIRECTORY = '/images/words'
const WORD_IMAGE_URLS: Record<string, string> = {
  challenge: '/images/challenge-climbing.jpg',
}

type FormType = (typeof FORM_TYPES)[number]

interface VocabularyFormRow {
  entry_id: string
  form_type: FormType
  form: string
  status: 'reviewed' | 'pending'
}

interface VocabularyMorphologyRow {
  entry_id: string
  segments_json: string
  gloss_zh: string
  status: 'reviewed' | 'pending'
}

interface VocabularyMnemonicRow {
  entry_id: string
  text_zh: string
  status: 'reviewed' | 'pending'
}

interface VocabularyDetails {
  senses: Array<{ id: number; partOfSpeech: string; definitionZh: string }>
  examples: Array<{
    id: number
    senseId: number | null
    sentence: string
    translationZh: string | null
    source: {
      provider: 'Tatoeba' | 'LLM' | 'Exam'
      sentenceId: number
      translationId: number | null
      owner: string | null
      license: string
      translationOwner: string | null
      translationLicense: string | null
      url: string
    }
  }>
  forms: Array<{ type: FormType; value: string; status: 'reviewed' | 'pending' }>
  morphology: {
    segments: Array<{ part: string; glossZh: string | null }>
    glossZh: string | null
    status: 'reviewed' | 'pending'
  } | null
  mnemonic: { textZh: string; status: 'reviewed' | 'pending' } | null
  formExamples: Array<{
    form: string
    formType: string
    partOfSpeech: string | null
    sentence: string
    translationZh: string | null
    source: {
      provider: 'Tatoeba'
      sentenceId: number
      translationId: number | null
      owner: string | null
      license: string
      translationOwner: string | null
      translationLicense: string | null
      url: string
    }
  }>
  relatedWords: Array<{
    lemma: string
    definitionZh: string
    sentence: string | null
    translationZh: string | null
  }>
  synonyms: Array<{
    synonym: string
    distinctionZh: string
    status: 'reviewed' | 'pending'
  }>
}

@Injectable()
export class LearningService {
  private readonly getNetworkWordImageUrls: () => ReadonlyMap<string, string>

  constructor(
    @Inject(DatabaseService) private readonly databases: DatabaseService,
    @Inject(APP_OPTIONS) private readonly options: AppOptions,
    @Inject(AnalyticsService) private readonly analytics: AnalyticsService,
  ) {
    this.getNetworkWordImageUrls = createWordImageUrlLoader(this.options.workspaceRoot)
  }

  /** Per-book progress overview plus today's learning numbers for the learn home page. */
  getTextbookOverview(user: AuthenticatedUser) {
    this.assertLearningEnabled(user)
    const now = this.options.now()
    const books = this.listTextbooksForUser(user)
    const wordCounts = this.countWordsByTextbook()
    const learnedByBook = this.countLearnedWordsByTextbook(user.id)
    const historyByBook = this.getHistoryByTextbook(user.id)

    const currentTextbookId = this.resolveCurrentTextbookId(user.currentTextbookId, books)
    const bookItems = books.map((book) => {
      const total = wordCounts.get(book.id) ?? 0
      const learned = learnedByBook.get(book.id) ?? 0
      const history = historyByBook.get(book.id) ?? []
      const dueReviews = history.filter(
        (item) => calculateDueAt(new Date(item.last_learned_at), item.learning_count) <= now,
      ).length
      return {
        id: book.id,
        title: book.title,
        label: textbookLabel(book.id),
        badge: textbookBadge(book.id),
        wordCount: total,
        learnedCount: learned,
        percent: total > 0 ? Math.round((learned / total) * 100) : 0,
        availableNewWords: Math.max(0, total - learned),
        dueReviews,
        current: book.id === currentTextbookId,
        status:
          book.id === currentTextbookId
            ? ('learning' as const)
            : learned > 0
              ? ('in_progress' as const)
              : ('not_started' as const),
      }
    })

    const nextBook =
      bookItems.find(
        (book) =>
          textbookOrderIndex(book.id) > textbookOrderIndex(currentTextbookId) &&
          book.availableNewWords > 0,
      ) ?? null
    const currentBook = bookItems.find((book) => book.current)!

    const todayKey = now.toISOString().slice(0, 10)
    const recordDays = this.databases.learning
      .prepare(
        `SELECT substr(learned_at, 1, 10) AS day, COUNT(*) AS count
         FROM learning_records
         WHERE user_id = ?
         GROUP BY day`,
      )
      .all(user.id) as Array<{ day: string; count: number }>
    const todayLearned = recordDays.find((row) => row.day === todayKey)?.count ?? 0

    return {
      currentTextbookId,
      textbooks: bookItems,
      nextTextbook: nextBook
        ? { id: nextBook.id, label: nextBook.label, availableNewWords: nextBook.availableNewWords }
        : null,
      today: {
        learnedCount: todayLearned,
        dueReviews: currentBook.dueReviews,
        newWords: currentBook.availableNewWords,
      },
      streakDays: this.calculateStreakDays(recordDays, now),
      dailyLearned: this.lastSevenDays(now, recordDays),
    }
  }

  /** Switch the user's current textbook; closes the active session so the next one draws from the new book. */
  setCurrentTextbook(user: AuthenticatedUser, input: SetCurrentTextbookDto) {
    this.assertLearningEnabled(user)
    const books = this.listTextbooksForUser(user)
    const book = books.find((item) => item.id === input.textbookId)
    if (!book) {
      throwApiError(404, 'TEXTBOOK_NOT_FOUND', '教材不存在', {
        availableTextbookIds: books.map((item) => item.id),
      })
    }
    const now = this.options.now()
    this.databases.learning
      .prepare('UPDATE users SET current_textbook_id = ?, updated_at = ? WHERE id = ?')
      .run(input.textbookId, now.toISOString(), user.id)
    this.databases.learning
      .prepare(
        `UPDATE learning_sessions
         SET status = 'completed', completed_at = COALESCE(completed_at, ?)
         WHERE user_id = ? AND status = 'active'`,
      )
      .run(now.toISOString(), user.id)
    return { user: { ...user, currentTextbookId: input.textbookId } }
  }

  getOrCreateSession(user: AuthenticatedUser) {
    this.assertLearningEnabled(user)
    const active = this.findActiveSession(user.id)
    if (active) {
      return this.serializeSession(active)
    }

    const now = this.options.now()
    const books = this.listTextbooksForUser(user)
    const textbookId = this.resolveCurrentTextbookId(user.currentTextbookId, books)
    const vocabularyRows = this.databases.vocabulary
      .prepare(
        `SELECT w.id AS word_id, w.unit_id, COALESCE(w.display_order, 2147483647) AS display_order
         FROM word_entries w
         JOIN units u ON u.id = w.unit_id
         WHERE w.textbook_id = ?
         ORDER BY u.ordinal, display_order, w.id`,
      )
      .all(textbookId) as VocabularyCandidateRow[]
    // 词表在 vocabulary 库、学习记录在 learning 库，SQLite 无法跨库 JOIN；在内存中按当前册过滤
    const textbookWordIds = new Set(vocabularyRows.map((row) => row.word_id))
    const historyRows = this.databases.learning
      .prepare(
        `SELECT word_id, COUNT(*) AS learning_count, MAX(learned_at) AS last_learned_at
         FROM learning_records
         WHERE user_id = ?
         GROUP BY word_id`,
      )
      .all(user.id) as HistoryRow[]
    const history: LearningHistory[] = historyRows
      .filter((row) => textbookWordIds.has(row.word_id))
      .map((row) => ({
        wordId: row.word_id,
        learningCount: row.learning_count,
        lastLearnedAt: new Date(row.last_learned_at),
      }))
    const learnedWordIds = new Set(history.map((item) => item.wordId))
    const unlearned: UnlearnedWord[] = vocabularyRows
      .filter((word) => !learnedWordIds.has(word.word_id))
      .map((word) => ({
        wordId: word.word_id,
        unitId: word.unit_id,
        displayOrder: word.display_order ?? Number.MAX_SAFE_INTEGER,
      }))
    const scheduled = selectLearningItems({
      history,
      unlearned,
      now,
      limit: SESSION_WORD_LIMIT,
      maxReviews: SESSION_REVIEW_LIMIT,
      maxNewWords: SESSION_NEW_LIMIT,
      random: this.options.random,
    })

    if (scheduled.length === 0) {
      this.throwNoWordsError(user.id, textbookId, books, now)
    }

    const unlearnedById = new Map(unlearned.map((word) => [word.wordId, word]))
    const unitId = scheduled.find((item) => item.kind === 'new')
      ? unlearnedById.get(scheduled.find((item) => item.kind === 'new')!.wordId)?.unitId ?? null
      : null
    const sessionId = randomUUID()
    const persistSession = this.databases.learning.transaction(() => {
      this.databases.learning
        .prepare(
          `INSERT INTO learning_sessions (id, user_id, unit_id, textbook_id, status, current_index, created_at)
           VALUES (?, ?, ?, ?, 'active', 0, ?)`,
        )
        .run(sessionId, user.id, unitId, textbookId, now.toISOString())
      const insertItem = this.databases.learning.prepare(
        `INSERT INTO learning_session_items (id, session_id, position, word_id, item_type)
         VALUES (?, ?, ?, ?, ?)`,
      )
      scheduled.forEach((item, position) => {
        insertItem.run(randomUUID(), sessionId, position, item.wordId, item.kind)
      })
    })
    persistSession()
    this.analytics.track('session_start', user.id, {
      sessionId,
      textbookId,
      reviewCount: scheduled.filter((item) => item.kind === 'review').length,
      newCount: scheduled.filter((item) => item.kind === 'new').length,
    })

    return this.serializeSession(this.findSessionForUser(sessionId, user.id)!)
  }

  createFeedback(user: AuthenticatedUser, input: CreateWordFeedbackDto) {
    this.assertLearningEnabled(user)
    const vocabularyWord = this.databases.vocabulary
      .prepare('SELECT id, lemma FROM word_entries WHERE id = ?')
      .get(input.wordId) as { id: string; lemma: string } | undefined
    if (!vocabularyWord) {
      throwApiError(404, 'WORD_NOT_FOUND', '词库中不存在该单词')
    }

    const uniqueItems = new Map<WordFeedbackIssueType, string | null>()
    for (const item of input.items) {
      const note =
        typeof item.note === 'string' && item.note.trim() !== '' ? item.note.trim() : null
      uniqueItems.set(item.issueType, note)
    }
    if (uniqueItems.size === 0) {
      throwApiError(422, 'FEEDBACK_ITEMS_REQUIRED', '请至少选择一个问题类型')
    }

    let sessionId: string | null = null
    if (typeof input.sessionId === 'string' && input.sessionId.trim() !== '') {
      const session = this.findSessionForUser(input.sessionId, user.id)
      if (!session) {
        throwApiError(404, 'SESSION_INVALID', '学习会话不存在或已失效')
      }
      sessionId = session.id
    }

    const createdAt = this.options.now().toISOString()
    const insert = this.databases.learning.prepare(
      `INSERT INTO word_feedback
        (id, user_id, word_id, lemma, session_id, issue_type, status, note, created_at, resolved_at)
       VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?, NULL)`,
    )
    const created = this.databases.learning.transaction(() => {
      return [...uniqueItems.entries()].map(([issueType, note]) => {
        const id = randomUUID()
        insert.run(
          id,
          user.id,
          vocabularyWord.id,
          vocabularyWord.lemma,
          sessionId,
          issueType,
          note,
          createdAt,
        )
        return {
          id,
          wordId: vocabularyWord.id,
          lemma: vocabularyWord.lemma,
          issueType,
          status: 'open' as const,
          sessionId,
          note,
          createdAt,
        }
      })
    })()

    this.analytics.track('feedback_submitted', user.id, {
      wordId: vocabularyWord.id,
      lemma: vocabularyWord.lemma,
      sessionId,
      issueTypes: created.map((item) => item.issueType),
    })

    return {
      wordId: vocabularyWord.id,
      lemma: vocabularyWord.lemma,
      sessionId,
      createdAt,
      items: created,
    }
  }

  listFeedback(user: AuthenticatedUser, query: ListWordFeedbackQueryDto = {}) {
    this.assertLearningEnabled(user)
    const issueType = query.issueType
    const status = query.status ?? 'open'
    const wordId = typeof query.wordId === 'string' && query.wordId.trim() !== '' ? query.wordId.trim() : undefined

    const clauses = ['status = ?']
    const params: Array<string> = [status]
    if (issueType) {
      clauses.push('issue_type = ?')
      params.push(issueType)
    }
    if (wordId) {
      clauses.push('word_id = ?')
      params.push(wordId)
    }

    const rows = this.databases.learning
      .prepare(
        `SELECT
           id,
           word_id,
           lemma,
           issue_type,
           status,
           session_id,
           note,
           created_at,
           resolved_at,
           COUNT(*) OVER (PARTITION BY word_id, issue_type) AS report_count
         FROM word_feedback
         WHERE ${clauses.join(' AND ')}
         ORDER BY created_at DESC
         LIMIT 500`,
      )
      .all(...params) as Array<{
      id: string
      word_id: string
      lemma: string
      issue_type: WordFeedbackIssueType
      status: WordFeedbackStatus
      session_id: string | null
      note: string | null
      created_at: string
      resolved_at: string | null
      report_count: number
    }>

    const items = rows.map((row) => ({
      id: row.id,
      wordId: row.word_id,
      lemma: row.lemma,
      issueType: row.issue_type,
      status: row.status,
      sessionId: row.session_id,
      note: row.note,
      createdAt: row.created_at,
      resolvedAt: row.resolved_at,
      reportCount: row.report_count,
    }))

    const summaryMap = new Map<string, {
      wordId: string
      lemma: string
      issueType: WordFeedbackIssueType
      count: number
      latestCreatedAt: string
    }>()
    for (const item of items) {
      const key = `${item.wordId}::${item.issueType}`
      const existing = summaryMap.get(key)
      if (!existing) {
        summaryMap.set(key, {
          wordId: item.wordId,
          lemma: item.lemma,
          issueType: item.issueType,
          count: item.reportCount,
          latestCreatedAt: item.createdAt,
        })
      }
    }

    return {
      items,
      summary: [...summaryMap.values()].sort((left, right) => {
        if (right.count !== left.count) return right.count - left.count
        return right.latestCreatedAt.localeCompare(left.latestCreatedAt)
      }),
    }
  }

  record(user: AuthenticatedUser, input: CreateLearningRecordDto) {
    this.assertLearningEnabled(user)
    const vocabularyWord = this.databases.vocabulary
      .prepare('SELECT id FROM word_entries WHERE id = ?')
      .get(input.wordId)
    if (!vocabularyWord) {
      throwApiError(404, 'WORD_NOT_FOUND', '词库中不存在该单词')
    }

    const persistRecord = this.databases.learning.transaction(() => {
      const item = this.databases.learning
        .prepare(
          `SELECT
             i.id,
             i.position,
             i.word_id,
             i.item_type,
             r.learned_at AS recorded_at,
             s.current_index AS session_current_index,
             s.status AS session_status
           FROM learning_session_items i
           JOIN learning_sessions s ON s.id = i.session_id
           LEFT JOIN learning_records r ON r.session_id = i.session_id AND r.word_id = i.word_id
           WHERE i.session_id = ? AND i.word_id = ? AND s.user_id = ?`,
        )
        .get(input.sessionId, input.wordId, user.id) as SessionItemRow | undefined
      if (!item) {
        throwApiError(404, 'LEARNING_SESSION_ITEM_NOT_FOUND', '学习会话中不存在该单词')
      }
      if (!item.recorded_at && item.position !== item.session_current_index) {
        throwApiError(409, 'LEARNING_ITEM_OUT_OF_ORDER', '请按会话顺序记录当前单词', {
          currentIndex: item.session_current_index,
        })
      }

      const proposedRecordedAt = this.options.now().toISOString()
      this.databases.learning
        .prepare(
          `INSERT OR IGNORE INTO learning_records
            (id, session_id, word_id, user_id, learned_at, score, process_data)
           VALUES (?, ?, ?, ?, ?, ?, ?)`,
        )
        .run(
          randomUUID(),
          input.sessionId,
          input.wordId,
          user.id,
          proposedRecordedAt,
          input.score ?? null,
          input.processData == null ? null : JSON.stringify(input.processData),
        )
      const persisted = this.databases.learning
        .prepare('SELECT learned_at FROM learning_records WHERE session_id = ? AND word_id = ?')
        .get(input.sessionId, input.wordId) as { learned_at: string }
      const progress = this.calculateProgress(input.sessionId)
      this.databases.learning
        .prepare(
          `UPDATE learning_sessions
           SET current_index = ?,
               status = CASE WHEN ? THEN 'completed' ELSE status END,
               completed_at = CASE WHEN ? THEN COALESCE(completed_at, ?) ELSE completed_at END
           WHERE id = ? AND user_id = ?`,
        )
        .run(
          progress.currentIndex,
          progress.completed ? 1 : 0,
          progress.completed ? 1 : 0,
          persisted.learned_at,
          input.sessionId,
          user.id,
        )
      return {
        recorded: true,
        recordedAt: persisted.learned_at,
        currentIndex: progress.currentIndex,
        completed: progress.completed,
        itemType: item.item_type,
      }
    })

    const result = persistRecord.immediate()
    this.analytics.track('word_recorded', user.id, {
      sessionId: input.sessionId,
      wordId: input.wordId,
      itemType: result.itemType,
      score: input.score ?? null,
    })
    if (result.completed) {
      const sessionRow = this.databases.learning
        .prepare('SELECT textbook_id FROM learning_sessions WHERE id = ?')
        .get(input.sessionId) as { textbook_id: string | null } | undefined
      this.analytics.track('session_complete', user.id, {
        sessionId: input.sessionId,
        textbookId: sessionRow?.textbook_id ?? null,
      })
    }
    return result
  }

  /** All textbooks from the vocabulary DB, in recommended learning order. */
  private listTextbooks(): TextbookRow[] {
    const rows = this.databases.vocabulary
      .prepare('SELECT id, title FROM textbooks')
      .all() as TextbookRow[]
    return rows.sort(
      (left, right) =>
        textbookOrderIndex(left.id) - textbookOrderIndex(right.id) ||
        left.id.localeCompare(right.id),
    )
  }

  /** Textbooks limited to the user's learning stage (elementary vs senior high), hiding deprecated legacy books. */
  private listTextbooksForUser(user: AuthenticatedUser): TextbookRow[] {
    return this.listTextbooks().filter(
      (book) => textbookStage(book.id) === user.learningStage && !isTextbookDeprecated(book.id),
    )
  }

  private countWordsByTextbook(): Map<string, number> {
    const rows = this.databases.vocabulary
      .prepare(
        `SELECT textbook_id, COUNT(*) AS count FROM word_entries GROUP BY textbook_id`,
      )
      .all() as TextbookWordCountRow[]
    return new Map(rows.map((row) => [row.textbook_id, row.count]))
  }

  /** word_id → textbook_id 映射（来自 vocabulary 库，用于 learning 库结果的内存关联）。 */
  private wordTextbookIndex(): Map<string, string> {
    const rows = this.databases.vocabulary
      .prepare('SELECT id, textbook_id FROM word_entries')
      .all() as Array<{ id: string; textbook_id: string }>
    return new Map(rows.map((row) => [row.id, row.textbook_id]))
  }

  private countLearnedWordsByTextbook(userId: string): Map<string, number> {
    const wordToTextbook = this.wordTextbookIndex()
    // 每个词一行（GROUP BY word_id），按册累加即「已学词数」
    const rows = this.databases.learning
      .prepare(
        `SELECT DISTINCT word_id
         FROM learning_records
         WHERE user_id = ?`,
      )
      .all(userId) as Array<{ word_id: string }>
    const result = new Map<string, number>()
    for (const row of rows) {
      const textbookId = wordToTextbook.get(row.word_id)
      if (!textbookId) continue
      result.set(textbookId, (result.get(textbookId) ?? 0) + 1)
    }
    return result
  }

  private getHistoryByTextbook(userId: string): Map<string, HistoryTextbookRow[]> {
    const wordToTextbook = this.wordTextbookIndex()
    const rows = this.databases.learning
      .prepare(
        `SELECT word_id, COUNT(*) AS learning_count, MAX(learned_at) AS last_learned_at
         FROM learning_records
         WHERE user_id = ?
         GROUP BY word_id`,
      )
      .all(userId) as Array<{
      word_id: string
      learning_count: number
      last_learned_at: string
    }>
    const result = new Map<string, HistoryTextbookRow[]>()
    for (const word of rows) {
      const textbookId = wordToTextbook.get(word.word_id)
      if (!textbookId) continue
      const row: HistoryTextbookRow = {
        word_id: word.word_id,
        textbook_id: textbookId,
        learning_count: word.learning_count,
        last_learned_at: word.last_learned_at,
      }
      const list = result.get(textbookId)
      if (list) {
        list.push(row)
      } else {
        result.set(textbookId, [row])
      }
    }
    return result
  }

  /** User's explicit choice wins; otherwise fall back to the configured default, then the first book. */
  private resolveCurrentTextbookId(
    currentTextbookId: string | null | undefined,
    books: TextbookRow[],
  ): string {
    // A user still on a hidden legacy book is migrated to its 2024 replacement.
    const requested = currentTextbookId ? replaceDeprecatedTextbook(currentTextbookId) : null
    if (requested && books.some((book) => book.id === requested)) {
      return requested
    }
    const preferred = this.options.vocabularyTextbookId
      ? replaceDeprecatedTextbook(this.options.vocabularyTextbookId)
      : null
    if (preferred && books.some((book) => book.id === preferred)) {
      return preferred
    }
    return books[0]?.id ?? AVAILABLE_TEXTBOOK_ORDER[0]
  }

  /** Consecutive-day learning streak ending today (or yesterday). */
  private calculateStreakDays(
    recordDays: Array<{ day: string; count: number }>,
    now: Date,
  ): number {
    const days = new Set(recordDays.filter((row) => row.count > 0).map((row) => row.day))
    if (days.size === 0) return 0
    const todayKey = now.toISOString().slice(0, 10)
    const yesterdayKey = new Date(now.getTime() - 24 * 60 * 60 * 1000)
      .toISOString()
      .slice(0, 10)
    let cursor = days.has(todayKey) ? todayKey : days.has(yesterdayKey) ? yesterdayKey : null
    if (!cursor) return 0
    let streak = 0
    while (cursor && days.has(cursor)) {
      streak += 1
      const previousDay = new Date(new Date(`${cursor}T00:00:00.000Z`).getTime() - 24 * 60 * 60 * 1000)
        .toISOString()
        .slice(0, 10)
      cursor = days.has(previousDay) ? previousDay : null
    }
    return streak
  }

  private lastSevenDays(
    now: Date,
    recordDays: Array<{ day: string; count: number }>,
  ): Array<{ day: string; count: number }> {
    const countByDay = new Map(recordDays.map((row) => [row.day, row.count]))
    const days: Array<{ day: string; count: number }> = []
    for (let offset = 6; offset >= 0; offset -= 1) {
      const day = new Date(now.getTime() - offset * 24 * 60 * 60 * 1000)
        .toISOString()
        .slice(0, 10)
      days.push({ day, count: countByDay.get(day) ?? 0 })
    }
    return days
  }

  /**
   * No schedulable words in the current book. If another book still has new
   * words, point the client at it so the UI can offer a one-tap switch.
   */
  private throwNoWordsError(
    userId: string,
    textbookId: string,
    books: TextbookRow[],
    now: Date,
  ): never {
    const wordCounts = this.countWordsByTextbook()
    const learnedByBook = this.countLearnedWordsByTextbook(userId)
    const nextBook =
      books.find(
        (book) =>
          book.id !== textbookId &&
          textbookOrderIndex(book.id) > textbookOrderIndex(textbookId) &&
          (wordCounts.get(book.id) ?? 0) - (learnedByBook.get(book.id) ?? 0) > 0,
      ) ?? null
    throwApiError(404, 'NO_WORDS_AVAILABLE', '当前教材没有到期复习词或未学新词', {
      textbookId,
      textbookLabel: textbookLabel(textbookId),
      nextTextbookId: nextBook?.id ?? null,
      nextTextbookLabel: nextBook ? textbookLabel(nextBook.id) : null,
      now: now.toISOString(),
    })
  }

  private assertLearningEnabled(user: AuthenticatedUser) {
    if (!user.learningStage) {
      throwApiError(409, 'LEARNING_STAGE_REQUIRED', '请先选择学习阶段')
    }
    if (!(SUPPORTED_STAGES as readonly string[]).includes(user.learningStage)) {
      throwApiError(422, 'STAGE_NOT_SUPPORTED', '当前仅支持小学与高中阶段学习')
    }
  }

  private findActiveSession(userId: string): LearningSessionRow | undefined {
    return this.databases.learning
      .prepare(
        `SELECT id, user_id, unit_id, status, current_index
         FROM learning_sessions
         WHERE user_id = ? AND status = 'active'
         ORDER BY created_at DESC
         LIMIT 1`,
      )
      .get(userId) as LearningSessionRow | undefined
  }

  private findSessionForUser(sessionId: string, userId: string): LearningSessionRow | undefined {
    return this.databases.learning
      .prepare(
        `SELECT id, user_id, unit_id, status, current_index
         FROM learning_sessions
         WHERE id = ? AND user_id = ?`,
      )
      .get(sessionId, userId) as LearningSessionRow | undefined
  }

  private serializeSession(session: LearningSessionRow) {
    const itemRows = this.databases.learning
      .prepare(
        `SELECT i.id, i.position, i.word_id, i.item_type, r.learned_at AS recorded_at
         FROM learning_session_items i
         LEFT JOIN learning_records r ON r.session_id = i.session_id AND r.word_id = i.word_id
         WHERE i.session_id = ?
         ORDER BY i.position`,
      )
      .all(session.id) as SessionItemRow[]
    const words = new Map(itemRows.map((item) => [item.word_id, this.getVocabularyWord(item.word_id)]))
    const details = this.getVocabularyDetails(itemRows.map((item) => item.word_id))
    const includeLastLearnedAt = this.options.nodeEnv !== 'production'
    const lastLearnedAtByWordId = includeLastLearnedAt
      ? this.getLastLearnedAtByWordIds(
          session.user_id,
          itemRows.map((item) => item.word_id),
        )
      : new Map<string, string>()
    const items = itemRows.map((item) => {
      const word = words.get(item.word_id)!
      const wordDetails = details.get(item.word_id)!
      return {
        id: item.id,
        position: item.position,
        type: item.item_type,
        recorded: item.recorded_at !== null,
        word: {
          id: word.id,
          lemma: word.lemma,
          unit: { id: word.unit_id, code: word.unit_code, title: word.unit_title },
          ipa: word.ipa,
          definitions: wordDetails.senses.map((sense) =>
            [sense.partOfSpeech.trim(), sense.definitionZh.trim()].filter(Boolean).join(' '),
          ),
          senses: wordDetails.senses,
          examples: wordDetails.examples,
          forms: wordDetails.forms,
          audioUrl: word.audio_path ? `/api/audio/${encodeURIComponent(word.id)}` : null,
          imageUrl: word.image_url,
          imageAlt: word.image_alt,
          morphology: wordDetails.morphology,
          mnemonic: wordDetails.mnemonic,
          formExamples: wordDetails.formExamples,
          synonyms: wordDetails.synonyms,
          relatedWords: wordDetails.relatedWords,
          ...(includeLastLearnedAt
            ? { lastLearnedAt: lastLearnedAtByWordId.get(item.word_id) ?? null }
            : {}),
        },
      }
    })

    return {
      sessionId: session.id,
      currentIndex: session.current_index,
      reviewCount: items.filter((item) => item.type === 'review').length,
      newCount: items.filter((item) => item.type === 'new').length,
      items,
    }
  }

  private getLastLearnedAtByWordIds(userId: string, wordIds: string[]): Map<string, string> {
    const uniqueWordIds = [...new Set(wordIds)]
    const result = new Map<string, string>()
    if (uniqueWordIds.length === 0) return result
    const placeholders = uniqueWordIds.map(() => '?').join(', ')
    const rows = this.databases.learning
      .prepare(
        `SELECT word_id, MAX(learned_at) AS last_learned_at
         FROM learning_records
         WHERE user_id = ? AND word_id IN (${placeholders})
         GROUP BY word_id`,
      )
      .all(userId, ...uniqueWordIds) as Array<{ word_id: string; last_learned_at: string }>
    for (const row of rows) {
      result.set(row.word_id, row.last_learned_at)
    }
    return result
  }

  private getVocabularyWord(wordId: string): VocabularyWordRow {
    const word = this.databases.vocabulary
      .prepare(
        `SELECT
           w.id,
           w.lemma,
           u.id AS unit_id,
           u.code AS unit_code,
           u.title AS unit_title,
           COALESCE(
             (SELECT p.ipa FROM pronunciations p
              WHERE p.entry_id = w.id AND p.ipa IS NOT NULL AND trim(p.ipa) <> ''
              ORDER BY CASE p.variant WHEN 'US' THEN 0 WHEN 'UK' THEN 1 ELSE 2 END, p.id LIMIT 1),
             (SELECT pe.phonetic_text FROM pronunciation_enrichments pe
              WHERE pe.entry_id = w.id AND pe.phonetic_text IS NOT NULL AND trim(pe.phonetic_text) <> ''
              ORDER BY pe.id LIMIT 1)
           ) AS ipa,
           (SELECT pe.audio_path FROM pronunciation_enrichments pe
            WHERE pe.entry_id = w.id AND pe.audio_path IS NOT NULL AND trim(pe.audio_path) <> ''
              AND pe.status = 'downloaded_pending'
            ORDER BY pe.id LIMIT 1) AS audio_path
         FROM word_entries w
         JOIN units u ON u.id = w.unit_id
         WHERE w.id = ?`,
      )
      .get(wordId) as VocabularyWordRow | undefined
    if (!word) {
      throwApiError(404, 'WORD_NOT_FOUND', '词库中不存在该单词')
    }
    const imageUrl =
      this.getNetworkWordImageUrls().get(word.id) ??
      WORD_IMAGE_URLS[word.lemma.trim().toLowerCase()] ??
      `${WORD_IMAGE_DIRECTORY}/${encodeURIComponent(word.id)}.svg`
    return {
      ...word,
      image_url: imageUrl,
      image_alt: `学习单词 ${word.lemma} 的插图`,
    }
  }

  private getVocabularyDetails(wordIds: string[]): Map<string, VocabularyDetails> {
    const uniqueWordIds = [...new Set(wordIds)]
    const details = new Map<string, VocabularyDetails>(
      uniqueWordIds.map((wordId) => [
        wordId,
        {
          senses: [],
          examples: [],
          forms: [],
          morphology: null,
          mnemonic: null,
          formExamples: [],
          synonyms: [],
          relatedWords: [],
        },
      ]),
    )
    if (uniqueWordIds.length === 0) {
      return details
    }

    const placeholders = uniqueWordIds.map(() => '?').join(', ')
    const senses = this.databases.vocabulary
      .prepare(
        `SELECT id, entry_id, part_of_speech, definition_zh
         FROM word_senses
         WHERE entry_id IN (${placeholders})
         ORDER BY entry_id, id`,
      )
      .all(...uniqueWordIds) as VocabularySenseRow[]
    for (const sense of senses) {
      details.get(sense.entry_id)!.senses.push({
        id: sense.id,
        partOfSpeech: sense.part_of_speech,
        definitionZh: sense.definition_zh,
      })
    }

    const exampleProviderOrder =
      "CASE s.provider WHEN 'LLM' THEN 0 WHEN 'Exam' THEN 1 ELSE 2 END"
    const examples = this.databases.vocabulary
      .prepare(
        `SELECT
           e.id, e.entry_id, e.sense_id, e.sentence, e.translation_zh,
           e.sentence_id, e.translation_id, e.owner, e.license,
           e.translation_owner, e.translation_license,
           e.source_url, s.provider
         FROM word_examples e
         JOIN sources s ON s.id = e.source_id
         WHERE e.entry_id IN (${placeholders})
         ORDER BY e.entry_id, ${exampleProviderOrder}, e.id`,
      )
      .all(...uniqueWordIds) as VocabularyExampleRow[]
    for (const example of examples) {
      const provider =
        example.provider === 'LLM' || example.provider === 'Exam'
          ? example.provider
          : 'Tatoeba'
      details.get(example.entry_id)!.examples.push({
        id: example.id,
        senseId: example.sense_id,
        sentence: example.sentence,
        translationZh: example.translation_zh,
        source: {
          provider,
          sentenceId: example.sentence_id,
          translationId: example.translation_id,
          owner: example.owner,
          license: example.license,
          translationOwner: example.translation_owner,
          translationLicense: example.translation_license,
          url: example.source_url,
        },
      })
    }

    const supportedFormTypes = FORM_TYPES.map(() => '?').join(', ')
    const reviewedForms = this.databases.vocabulary
      .prepare(
        `SELECT entry_id, form_type, form, verification_status AS status
         FROM word_forms
         WHERE entry_id IN (${placeholders})
           AND form_type IN (${supportedFormTypes})
           AND verification_status IN ('reviewed', 'pending')`,
      )
      .all(...uniqueWordIds, ...FORM_TYPES) as VocabularyFormRow[]
    const generatedForms = this.databases.vocabulary
      .prepare(
        `SELECT entry_id, form_type, form, review_status AS status
         FROM form_enrichments
         WHERE entry_id IN (${placeholders})
           AND form_type IN (${supportedFormTypes})
           AND review_status IN ('reviewed', 'pending')
           AND status <> 'rejected'`,
      )
      .all(...uniqueWordIds, ...FORM_TYPES) as VocabularyFormRow[]
    const formRowsByKey = new Map<string, VocabularyFormRow>()
    for (const form of [...generatedForms, ...reviewedForms]) {
      const key = `${form.entry_id}\u0000${form.form_type}\u0000${form.form}`
      const existing = formRowsByKey.get(key)
      if (!existing || form.status === 'reviewed') {
        formRowsByKey.set(key, form)
      }
    }
    for (const form of formRowsByKey.values()) {
      details.get(form.entry_id)!.forms.push({
        type: form.form_type,
        value: form.form,
        status: form.status,
      })
    }
    for (const detail of details.values()) {
      detail.forms.sort((left, right) =>
        left.type === right.type
          ? left.value.localeCompare(right.value)
          : left.type.localeCompare(right.type),
      )
    }

    if (this.hasMemoryAidTables()) {
      const morphologies = this.databases.vocabulary
        .prepare(
          `SELECT entry_id, segments_json, gloss_zh, verification_status AS status
           FROM word_morphology
           WHERE entry_id IN (${placeholders})
             AND verification_status IN ('reviewed', 'pending')`,
        )
        .all(...uniqueWordIds) as VocabularyMorphologyRow[]
      for (const row of morphologies) {
        let segments: Array<{ part: string; glossZh: string | null }> = []
        try {
          const parsed = JSON.parse(row.segments_json) as unknown
          if (
            Array.isArray(parsed) &&
            parsed.every(
              (segment) =>
                typeof segment === 'object' &&
                segment !== null &&
                typeof (segment as { part?: unknown }).part === 'string',
            )
          ) {
            segments = (parsed as Array<{ part: string; glossZh?: string | null }>).map(
              (segment) => ({
                part: segment.part,
                glossZh: typeof segment.glossZh === 'string' ? segment.glossZh : null,
              }),
            )
          }
        } catch {
          segments = []
        }
        details.get(row.entry_id)!.morphology = {
          segments,
          glossZh: row.gloss_zh.trim() || null,
          status: row.status,
        }
      }

      try {
        const mnemonics = this.databases.vocabulary
          .prepare(
            `SELECT entry_id, text_zh, verification_status AS status
             FROM word_mnemonics
             WHERE entry_id IN (${placeholders})
               AND verification_status IN ('reviewed', 'pending')`,
          )
          .all(...uniqueWordIds) as VocabularyMnemonicRow[]
        for (const row of mnemonics) {
          details.get(row.entry_id)!.mnemonic = {
            textZh: row.text_zh,
            status: row.status,
          }
        }
      } catch {
        // word_mnemonics missing: leave mnemonic null
      }
    }

    // Inflection-form examples (word_form_examples), tolerating older DBs
    // that predate the table.
    try {
      const formExamples = this.databases.vocabulary
        .prepare(
          `SELECT
             entry_id, form, form_type, part_of_speech, sentence,
             translation_zh, sentence_id, translation_id, owner, license,
             translation_owner, translation_license, source_url
           FROM word_form_examples
           WHERE entry_id IN (${placeholders})
             AND verification_status IN ('pending', 'reviewed')
           ORDER BY entry_id, form, id`,
        )
        .all(...uniqueWordIds) as Array<{
        entry_id: string
        form: string
        form_type: string
        part_of_speech: string | null
        sentence: string
        translation_zh: string | null
        sentence_id: number
        translation_id: number | null
        owner: string | null
        license: string
        translation_owner: string | null
        translation_license: string | null
        source_url: string
      }>
      for (const row of formExamples) {
        details.get(row.entry_id)!.formExamples.push({
          form: row.form,
          formType: row.form_type,
          partOfSpeech: row.part_of_speech,
          sentence: row.sentence,
          translationZh: row.translation_zh,
          source: {
            provider: 'Tatoeba',
            sentenceId: row.sentence_id,
            translationId: row.translation_id,
            owner: row.owner,
            license: row.license,
            translationOwner: row.translation_owner,
            translationLicense: row.translation_license,
            url: row.source_url,
          },
        })
      }
    } catch {
      // word_form_examples missing: leave formExamples empty
    }

    // Near-synonym distinctions (word_synonyms), tolerating older DBs that
    // predate the table (created by scripts/enrich_pep_2024.py).
    try {
      const synonymRows = this.databases.vocabulary
        .prepare(
          `SELECT entry_id, synonym, distinction_zh, verification_status AS status
           FROM word_synonyms
           WHERE entry_id IN (${placeholders})
             AND verification_status IN ('reviewed', 'pending')
           ORDER BY entry_id, id`,
        )
        .all(...uniqueWordIds) as Array<{
        entry_id: string
        synonym: string
        distinction_zh: string
        status: 'reviewed' | 'pending'
      }>
      for (const row of synonymRows) {
        details.get(row.entry_id)!.synonyms.push({
          synonym: row.synonym,
          distinctionZh: row.distinction_zh,
          status: row.status,
        })
      }
    } catch {
      // word_synonyms missing: leave synonyms empty
    }

    // Same-root family words: derive the root from morphology segments and
    // find other entries sharing that root. Tolerate older DBs without the
    // morphology table (the whole block falls back to an empty family).
    try {
    const relatedRows = this.databases.vocabulary
      .prepare(
        `SELECT
           m.entry_id, m.segments_json, e.lemma,
           COALESCE(
             (SELECT s.definition_zh FROM word_senses s
              WHERE s.entry_id = e.id AND s.verification_status IN ('reviewed', 'pending')
              ORDER BY s.id LIMIT 1),
             ''
           ) AS definition_zh,
           (SELECT w.sentence FROM word_examples w
            WHERE w.entry_id = e.id AND w.verification_status IN ('reviewed', 'pending')
            ORDER BY w.id LIMIT 1) AS sentence,
           (SELECT w.translation_zh FROM word_examples w
            WHERE w.entry_id = e.id AND w.verification_status IN ('reviewed', 'pending')
            ORDER BY w.id LIMIT 1) AS translation_zh
         FROM word_morphology m
         JOIN word_entries e ON e.id = m.entry_id
         WHERE m.verification_status IN ('reviewed', 'pending')
           AND m.entry_id NOT IN (${placeholders})`,
      )
      .all(...uniqueWordIds) as Array<{
      entry_id: string
      segments_json: string
      lemma: string
      definition_zh: string
      sentence: string | null
      translation_zh: string | null
    }>

    const prefixSet = new Set<string>([
      'ab','ad','aero','ante','anti','astro','auto','bi','bio','circum','co','col',
      'com','con','contra','cor','counter','cyber','de','dis','eco','ef','em','en',
      'enter','equi','ex','extra','fore','geo','il','im','in','inter','ir','micro',
      'mid','mini','mis','mono','multi','non','ob','out','over','para','per','peri',
      'photo','poly','post','pre','pro','psych','re','semi','sub','super','sup','sur',
      'sym','syn','tele','therm','trans','tri','ultra','un','under','up','with',
    ])
    const suffixSet = new Set<string>([
      'able','al','ance','ancy','ant','ar','ary','ate','ation','ative','ed','en',
      'ence','ency','ent','er','ern','es','est','ful','hood','ial','ian','ible','ic',
      'ical','ify','ing','ion','ious','ise','ish','ism','ist','ity','ive','ization',
      'ize','less','logy','ly','ment','ness','ology','or','ory','ous','ship','sion',
      'tion','tude','ure','y',
    ])

    const rootByEntry = new Map<string, string>()
    for (const row of relatedRows) {
      let segments: Array<{ part: string }> = []
      try {
        const parsed = JSON.parse(row.segments_json) as unknown
        if (Array.isArray(parsed)) {
          segments = (parsed as Array<{ part: string }>).filter(
            (segment) => typeof segment?.part === 'string',
          )
        }
      } catch {
        segments = []
      }
      const rootCandidates = segments
        .map((segment) => segment.part.toLowerCase())
        .filter((part) => !prefixSet.has(part) && !suffixSet.has(part))
      if (rootCandidates.length === 0) continue
      rootByEntry.set(row.entry_id, rootCandidates.sort((a, b) => b.length - a.length)[0])
    }

    for (const wordId of uniqueWordIds) {
      const detail = details.get(wordId)!
      if (!detail.morphology) continue
      const ownRoots = detail.morphology.segments
        .map((segment) => segment.part.toLowerCase())
        .filter((part) => !prefixSet.has(part) && !suffixSet.has(part))
      if (ownRoots.length === 0) continue
      const ownRoot = ownRoots.sort((a, b) => b.length - a.length)[0]
      const candidates = new Map<string, (typeof relatedRows)[number]>()
      for (const row of relatedRows) {
        const otherRoot = rootByEntry.get(row.entry_id)
        if (otherRoot && otherRoot === ownRoot) {
          candidates.set(row.entry_id, row)
        }
      }
      detail.relatedWords = [...candidates.values()].slice(0, 8).map((row) => ({
        lemma: row.lemma,
        definitionZh: row.definition_zh,
        sentence: row.sentence,
        translationZh: row.translation_zh,
      }))
    }
    } catch {
      // word_morphology missing: leave relatedWords empty
    }

    return details
  }

  private memoryAidTablesReady: boolean | null = null

  /** Memory-aid tables are created by the enrichment pipeline; tolerate older DBs. */
  private hasMemoryAidTables(): boolean {
    if (this.memoryAidTablesReady !== null) return this.memoryAidTablesReady
    try {
      const row = this.databases.vocabulary
        .prepare(
          `SELECT COUNT(*) AS n FROM sqlite_master
           WHERE type = 'table' AND name = 'word_morphology'`,
        )
        .get() as { n: number }
      this.memoryAidTablesReady = row.n > 0
    } catch {
      this.memoryAidTablesReady = false
    }
    return this.memoryAidTablesReady
  }

  private calculateProgress(sessionId: string) {
    const row = this.databases.learning
      .prepare(
        `SELECT
           COUNT(*) AS total,
           COUNT(r.id) AS recorded,
           MIN(CASE WHEN r.id IS NULL THEN i.position END) AS next_position
         FROM learning_session_items i
         LEFT JOIN learning_records r ON r.session_id = i.session_id AND r.word_id = i.word_id
         WHERE i.session_id = ?`,
      )
      .get(sessionId) as { total: number; recorded: number; next_position: number | null }
    return {
      currentIndex: row.next_position ?? row.total,
      completed: row.total > 0 && row.recorded === row.total,
    }
  }
}
