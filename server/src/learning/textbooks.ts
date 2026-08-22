/** Ordered textbook metadata derived from vocabulary DB ids (pep-primary-3a … pep-2019-x4). */
export interface TextbookMeta {
  id: string
  label: string
  title: string
}

/** Recommended learning order: 小学三年级上 → 六年级下, then 必修一 → 选必四. */
export const TEXTBOOK_ORDER = [
  'pep-primary-3a',
  'pep-primary-3b',
  'pep-primary-4a',
  'pep-primary-4b',
  'pep-primary-5a',
  'pep-primary-5b',
  'pep-primary-6a',
  'pep-primary-6b',
  'pep-2019-b1',
  'pep-2019-b2',
  'pep-2019-b3',
  'pep-2019-x1',
  'pep-2019-x2',
  'pep-2019-x3',
  'pep-2019-x4',
] as const

/** Stages that have vocabulary content in the database. */
export const SUPPORTED_STAGES = ['elementary', 'high'] as const

const TEXTBOOK_LABELS: Record<string, string> = {
  'pep-primary-3a': '三年级上',
  'pep-primary-3b': '三年级下',
  'pep-primary-4a': '四年级上',
  'pep-primary-4b': '四年级下',
  'pep-primary-5a': '五年级上',
  'pep-primary-5b': '五年级下',
  'pep-primary-6a': '六年级上',
  'pep-primary-6b': '六年级下',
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

/** Short badge label like 3A/6B for primary books and B1/X2 for senior high books. */
export function textbookBadge(textbookId: string): string {
  const primaryMatch = /^pep-primary-(\d)([ab])$/.exec(textbookId)
  if (primaryMatch) {
    return `${primaryMatch[1]}${primaryMatch[2].toUpperCase()}`
  }
  const match = /^pep-2019-([bx])(\d)$/.exec(textbookId)
  if (!match) return textbookId.slice(-2).toUpperCase()
  return `${match[1].toUpperCase()}${match[2]}`
}

/** Index of a textbook in the recommended order; unknown ids sort last. */
export function textbookOrderIndex(textbookId: string): number {
  const index = (TEXTBOOK_ORDER as readonly string[]).indexOf(textbookId)
  return index === -1 ? Number.MAX_SAFE_INTEGER : index
}

/** Learning stage a textbook belongs to; pep-primary-* books are elementary, the rest senior high. */
export function textbookStage(textbookId: string): 'elementary' | 'high' {
  return textbookId.startsWith('pep-primary-') ? 'elementary' : 'high'
}
