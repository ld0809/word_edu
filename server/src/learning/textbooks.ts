/** Ordered textbook metadata derived from vocabulary DB ids (pep-primary-3a … pep-2019-x4). */
export interface TextbookMeta {
  id: string
  label: string
  title: string
}

/**
 * Recommended learning order: 2024 修订版三年级上 → 六年级上, then the legacy
 * 五下/六下 (no 2024 revision published yet), then 2024 修订版初中七上 →
 * 九下, then 必修一 → 选必四. Hidden legacy books stay listed so ordering
 * helpers keep working for their words.
 */
export const TEXTBOOK_ORDER = [
  'pep-2024-3a',
  'pep-2024-3b',
  'pep-2024-4a',
  'pep-2024-4b',
  'pep-2024-5a',
  'pep-2024-6a',
  'pep-primary-5b',
  'pep-primary-6b',
  'pep-primary-3a',
  'pep-primary-3b',
  'pep-primary-4a',
  'pep-primary-4b',
  'pep-primary-5a',
  'pep-primary-6a',
  'pep-2024-7a',
  'pep-2024-7b',
  'pep-2024-8a',
  'pep-2024-8b',
  'pep-2024-9a',
  'pep-2024-9b',
  'pep-2019-b1',
  'pep-2019-b2',
  'pep-2019-b3',
  'pep-2019-x1',
  'pep-2019-x2',
  'pep-2019-x3',
  'pep-2019-x4',
] as const

/** Stages that have vocabulary content in the database. */
export const SUPPORTED_STAGES = ['elementary', 'middle', 'high'] as const

/**
 * Legacy primary books hidden from user-facing textbook pickers because the
 * matching grade already has a published 2024 revision book. Vocabulary data
 * itself stays in the DB (SEO pages / word lookups keep working); only the
 * entry points are removed. pep-primary-5b/6b stay visible until the 2024
 * revision of those two books is published (expected spring 2027).
 */
export const DEPRECATED_TEXTBOOKS: Readonly<Record<string, string>> = {
  'pep-primary-3a': 'pep-2024-3a',
  'pep-primary-3b': 'pep-2024-3b',
  'pep-primary-4a': 'pep-2024-4a',
  'pep-primary-4b': 'pep-2024-4b',
  'pep-primary-5a': 'pep-2024-5a',
  'pep-primary-6a': 'pep-2024-6a',
}

/** True when the book is hidden from user-facing pickers (data is kept). */
export function isTextbookDeprecated(textbookId: string): boolean {
  return Object.hasOwn(DEPRECATED_TEXTBOOKS, textbookId)
}

/** Map a hidden legacy book to its 2024 replacement; unknown ids pass through. */
export function replaceDeprecatedTextbook(textbookId: string): string {
  return DEPRECATED_TEXTBOOKS[textbookId] ?? textbookId
}

const TEXTBOOK_LABELS: Record<string, string> = {
  'pep-primary-3a': '三年级上',
  'pep-primary-3b': '三年级下',
  'pep-primary-4a': '四年级上',
  'pep-primary-4b': '四年级下',
  'pep-primary-5a': '五年级上',
  'pep-primary-5b': '五年级下',
  'pep-primary-6a': '六年级上',
  'pep-primary-6b': '六年级下',
  'pep-2024-3a': '三年级上（2024）',
  'pep-2024-3b': '三年级下（2024）',
  'pep-2024-4a': '四年级上（2024）',
  'pep-2024-4b': '四年级下（2024）',
  'pep-2024-5a': '五年级上（2024）',
  'pep-2024-6a': '六年级上（2024）',
  'pep-2024-7a': '七年级上（2024）',
  'pep-2024-7b': '七年级下（2024）',
  'pep-2024-8a': '八年级上（2024）',
  'pep-2024-8b': '八年级下（2024）',
  'pep-2024-9a': '九年级上（2024）',
  'pep-2024-9b': '九年级下（2024）',
  'pep-2019-b1': '必修一',
  'pep-2019-b2': '必修二',
  'pep-2019-b3': '必修三',
  'pep-2019-x1': '选择性必修一',
  'pep-2019-x2': '选择性必修二',
  'pep-2019-x3': '选择性必修三',
  'pep-2019-x4': '选择性必修四',
}

export function textbookLabel(textbookId: string): string {
  return TEXTBOOK_LABELS[textbookId] ?? textbookId
}

/** Short badge label like 3A/6B for primary books, 新3A for the 2024 revision, and B1/X2 for senior high books. */
export function textbookBadge(textbookId: string): string {
  const match = /^pep-(?:primary|2024)-(\d)([ab])$/.exec(textbookId)
  if (match) {
    const grade = `${match[1]}${match[2].toUpperCase()}`
    return textbookId.startsWith('pep-2024-') ? `新${grade}` : grade
  }
  const highMatch = /^pep-2019-([bx])(\d)$/.exec(textbookId)
  if (!highMatch) return textbookId.slice(-2).toUpperCase()
  return `${highMatch[1].toUpperCase()}${highMatch[2]}`
}

/** Index of a textbook in the recommended order; unknown ids sort last. */
export function textbookOrderIndex(textbookId: string): number {
  const index = (TEXTBOOK_ORDER as readonly string[]).indexOf(textbookId)
  return index === -1 ? Number.MAX_SAFE_INTEGER : index
}

/** Recommended order restricted to books visible in user-facing pickers. */
export const AVAILABLE_TEXTBOOK_ORDER: readonly string[] = (
  TEXTBOOK_ORDER as readonly string[]
).filter((id) => !isTextbookDeprecated(id))

/**
 * Learning stage a textbook belongs to: pep-primary-* and pep-2024-(3-6)[ab]
 * are elementary, pep-2024-(7-9)[ab] are middle, pep-2019-* are senior high.
 */
export function textbookStage(textbookId: string): 'elementary' | 'middle' | 'high' {
  const match = /^pep-2024-(\d)[ab]$/.exec(textbookId)
  if (match) {
    const grade = parseInt(match[1], 10)
    return grade <= 6 ? 'elementary' : 'middle'
  }
  if (textbookId.startsWith('pep-primary-')) return 'elementary'
  return 'high'
}

/**
 * Stage bucket used for grouping on the landing page and in any UI surface that
 * asks "which school stage is this book from?" pep-primary-* / pep-2024-(3-6)[ab]
 * primary books all share `primary`; pep-2024-(7-9)[ab] middle school books use
 * `middle`; pep-2019-* senior high books use `high`.
 */
export interface TextbookGradeGroup {
  id: 'primary' | 'middle' | 'high'
  label: string
}

const GRADE_GROUP_PRIMARY: TextbookGradeGroup = { id: 'primary', label: '小学' }
const GRADE_GROUP_MIDDLE: TextbookGradeGroup = { id: 'middle', label: '初中' }
const GRADE_GROUP_HIGH: TextbookGradeGroup = { id: 'high', label: '高中' }

export function textbookGradeGroup(textbookId: string): TextbookGradeGroup {
  const stage = textbookStage(textbookId)
  if (stage === 'elementary') return GRADE_GROUP_PRIMARY
  if (stage === 'middle') return GRADE_GROUP_MIDDLE
  return GRADE_GROUP_HIGH
}

/** Display order for stage buckets on landing pages. */
export const GRADE_GROUP_ORDER: readonly TextbookGradeGroup['id'][] = ['primary', 'middle', 'high']

/** Stable lookup table used by the UI to label stage buckets in order. */
export const GRADE_GROUPS: Record<TextbookGradeGroup['id'], TextbookGradeGroup> = {
  primary: GRADE_GROUP_PRIMARY,
  middle: GRADE_GROUP_MIDDLE,
  high: GRADE_GROUP_HIGH,
}
