import { Inject, Injectable } from '@nestjs/common'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'
import { DatabaseService } from '../database/database.service.js'
import { createAiWordImageUrlLoader, sharedWordImageKey } from '../learning/word-image-manifest.js'
import {
  isTextbookDeprecated,
  textbookBadge,
  textbookGradeGroup,
  textbookLabel,
  textbookOrderIndex,
} from '../learning/textbooks.js'

export interface PublicWordSummary {
  id: string
  lemma: string
  ipa: string | null
  partOfSpeech: string | null
  definitionZh: string | null
}

export interface PublicWordDetail {
  id: string
  lemma: string
  ipa: string | null
  textbookId: string
  textbookLabel: string
  unitCode: string
  unitTitle: string
  definitions: Array<{ partOfSpeech: string; definitionZh: string }>
  examples: Array<{ sentence: string; translationZh: string | null; url: string }>
  forms: Array<{ type: string; value: string }>
  morphology: { segments: Array<{ part: string; glossZh: string | null }>; glossZh: string | null } | null
  mnemonic: string | null
  /** AI 助记图 URL；网络搜索图与 SVG 插图已下线，无 AI 图时为 null */
  imageUrl: string | null
}

interface PublicTextbookRow {
  id: string
  title: string
  word_count: number
}

interface PublicWordRow {
  id: string
  lemma: string
  ipa: string | null
  textbook_id: string
  unit_code: string
  unit_title: string
}

const PAGE_SIZE_DEFAULT = 60
const PAGE_SIZE_MAX = 200

/** Read-only catalog endpoints for SEO landing/index/detail pages; no auth required. */
@Injectable()
export class PublicService {
  private readonly getAiWordImageUrls: () => ReadonlyMap<string, string>

  constructor(
    @Inject(DatabaseService) private readonly databases: DatabaseService,
    @Inject(APP_OPTIONS) private readonly options: AppOptions,
  ) {
    this.getAiWordImageUrls = createAiWordImageUrlLoader(this.options.workspaceRoot)
  }

  landing() {
    const textbooks = this.listTextbooks()
    const totalWords = textbooks.reduce((sum, book) => sum + book.word_count, 0)
    return {
      totalWords,
      textbookCount: textbooks.length,
      textbooks: textbooks.map((book) => {
        const gradeGroup = textbookGradeGroup(book.id)
        return {
          id: book.id,
          title: book.title,
          label: textbookLabel(book.id),
          badge: textbookBadge(book.id),
          wordCount: book.word_count,
          gradeGroupId: gradeGroup.id,
          gradeGroupLabel: gradeGroup.label,
        }
      }),
    }
  }

  /** Public catalog list; hidden legacy books are filtered out but their words stay queryable. */
  listTextbooks(): PublicTextbookRow[] {
    const rows = this.databases.vocabulary
      .prepare(
        `SELECT t.id, t.title, COUNT(w.id) AS word_count
         FROM textbooks t
         LEFT JOIN word_entries w ON w.textbook_id = t.id
         GROUP BY t.id
         ORDER BY t.id`,
      )
      .all() as PublicTextbookRow[]
    return rows
      .filter((row) => !isTextbookDeprecated(row.id))
      .sort(
        (left, right) =>
          textbookOrderIndex(left.id) - textbookOrderIndex(right.id) ||
          left.id.localeCompare(right.id),
      )
  }

  listWords(query: {
    textbookId?: string
    letter?: string
    q?: string
    page?: number
    pageSize?: number
  }) {
    const pageSize = Math.min(
      Math.max(query.pageSize ?? PAGE_SIZE_DEFAULT, 1),
      PAGE_SIZE_MAX,
    )
    const page = Math.max(query.page ?? 1, 1)
    const clauses: string[] = []
    const params: Array<string | number> = []

    if (query.textbookId) {
      clauses.push('w.textbook_id = ?')
      params.push(query.textbookId)
    }
    if (query.letter && /^[a-zA-Z]$/.test(query.letter)) {
      clauses.push("substr(w.lemma, 1, 1) = ? COLLATE NOCASE")
      params.push(query.letter.toLowerCase())
    }
    if (query.q && query.q.trim() !== '') {
      clauses.push('w.lemma LIKE ?')
      params.push(`${query.q.trim()}%`)
    }

    const where = clauses.length > 0 ? `WHERE ${clauses.join(' AND ')}` : ''
    const total = (
      this.databases.vocabulary
        .prepare(`SELECT COUNT(*) AS n FROM word_entries w ${where}`)
        .get(...(params as string[])) as { n: number }
    ).n
    const rows = this.databases.vocabulary
      .prepare(
        `SELECT
           w.id, w.lemma,
           (SELECT p.ipa FROM pronunciations p
            WHERE p.entry_id = w.id AND p.ipa IS NOT NULL AND trim(p.ipa) <> ''
            ORDER BY CASE p.variant WHEN 'US' THEN 0 WHEN 'UK' THEN 1 ELSE 2 END, p.id LIMIT 1) AS ipa,
           (SELECT s.part_of_speech FROM word_senses s
            WHERE s.entry_id = w.id AND s.verification_status IN ('reviewed', 'pending')
            ORDER BY s.id LIMIT 1) AS part_of_speech,
           (SELECT s.definition_zh FROM word_senses s
            WHERE s.entry_id = w.id AND s.verification_status IN ('reviewed', 'pending')
            ORDER BY s.id LIMIT 1) AS definition_zh
         FROM word_entries w
         ${where}
         ORDER BY w.lemma COLLATE NOCASE
         LIMIT ? OFFSET ?`,
      )
      .all(...(params as string[]), pageSize, (page - 1) * pageSize) as Array<
      PublicWordSummary & { part_of_speech: string | null; definition_zh: string | null }
    >

    return {
      total,
      page,
      pageSize,
      items: rows.map((row) => ({
        id: row.id,
        lemma: row.lemma,
        ipa: row.ipa,
        partOfSpeech: row.part_of_speech,
        definitionZh: row.definition_zh,
      })),
    }
  }

  getWord(wordId: string): PublicWordDetail | null {
    const row = this.databases.vocabulary
      .prepare(
        `SELECT
           w.id, w.lemma,
           (SELECT p.ipa FROM pronunciations p
            WHERE p.entry_id = w.id AND p.ipa IS NOT NULL AND trim(p.ipa) <> ''
            ORDER BY CASE p.variant WHEN 'US' THEN 0 WHEN 'UK' THEN 1 ELSE 2 END, p.id LIMIT 1) AS ipa,
           w.textbook_id, u.code AS unit_code, u.title AS unit_title
         FROM word_entries w
         JOIN units u ON u.id = w.unit_id
         WHERE w.id = ?`,
      )
      .get(wordId) as PublicWordRow | undefined
    if (!row) return null

    const senses = this.databases.vocabulary
      .prepare(
        `SELECT part_of_speech, definition_zh
         FROM word_senses
         WHERE entry_id = ? AND verification_status IN ('reviewed', 'pending')
         ORDER BY id
         LIMIT 10`,
      )
      .all(wordId) as Array<{ part_of_speech: string; definition_zh: string }>

    const examples = this.databases.vocabulary
      .prepare(
        `SELECT e.sentence, e.translation_zh, e.source_url
         FROM word_examples e
         JOIN sources s ON s.id = e.source_id
         WHERE e.entry_id = ? AND e.verification_status IN ('reviewed', 'pending')
         ORDER BY CASE s.provider WHEN 'LLM' THEN 0 WHEN 'Exam' THEN 1 ELSE 2 END, e.id
         LIMIT 5`,
      )
      .all(wordId) as Array<{ sentence: string; translation_zh: string | null; source_url: string }>

    const forms = this.databases.vocabulary
      .prepare(
        `SELECT form_type, form
         FROM word_forms
         WHERE entry_id = ? AND verification_status IN ('reviewed', 'pending')
         ORDER BY form_type
         LIMIT 12`,
      )
      .all(wordId) as Array<{ form_type: string; form: string }>

    let morphology: PublicWordDetail['morphology'] = null
    try {
      const morphRow = this.databases.vocabulary
        .prepare(
          `SELECT segments_json, gloss_zh
           FROM word_morphology
           WHERE entry_id = ? AND verification_status IN ('reviewed', 'pending')
           LIMIT 1`,
        )
        .get(wordId) as { segments_json: string; gloss_zh: string | null } | undefined
      if (morphRow) {
        try {
          const parsed = JSON.parse(morphRow.segments_json) as unknown
          if (Array.isArray(parsed)) {
            morphology = {
              segments: (parsed as Array<{ part: string; glossZh?: string | null }>)
                .filter((segment) => typeof segment?.part === 'string')
                .map((segment) => ({
                  part: segment.part,
                  glossZh: typeof segment.glossZh === 'string' ? segment.glossZh : null,
                })),
              glossZh: morphRow.gloss_zh?.trim() || null,
            }
          }
        } catch {
          morphology = null
        }
      }
    } catch {
      // table missing on older DBs
    }

    let mnemonic: string | null = null
    try {
      const mnemonicRow = this.databases.vocabulary
        .prepare(
          `SELECT text_zh FROM word_mnemonics
           WHERE entry_id = ? AND verification_status IN ('reviewed', 'pending')
           LIMIT 1`,
        )
        .get(wordId) as { text_zh: string } | undefined
      mnemonic = mnemonicRow?.text_zh ?? null
    } catch {
      // table missing on older DBs
    }

    const imageUrls = this.getAiWordImageUrls()
    const imageUrl =
      imageUrls.get(row.id) ?? imageUrls.get(sharedWordImageKey(row.id)) ?? null

    return {
      id: row.id,
      lemma: row.lemma,
      ipa: row.ipa,
      textbookId: row.textbook_id,
      textbookLabel: textbookLabel(row.textbook_id),
      unitCode: row.unit_code,
      unitTitle: row.unit_title,
      definitions: senses.map((sense) => ({
        partOfSpeech: sense.part_of_speech,
        definitionZh: sense.definition_zh,
      })),
      examples: examples.map((example) => ({
        sentence: example.sentence,
        translationZh: example.translation_zh,
        url: example.source_url,
      })),
      forms: forms.map((form) => ({ type: form.form_type, value: form.form })),
      morphology,
      mnemonic,
      imageUrl,
    }
  }

  /** Entry ids for sitemap generation (build-time SEO script may shell this or query directly). */
  listAllWordIds(): string[] {
    const rows = this.databases.vocabulary
      .prepare('SELECT id FROM word_entries ORDER BY lemma COLLATE NOCASE')
      .all() as Array<{ id: string }>
    return rows.map((row) => row.id)
  }
}
