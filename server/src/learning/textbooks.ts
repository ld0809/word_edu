/** Ordered textbook metadata derived from vocabulary DB ids (pep-2019-b1 … x4). */
export interface TextbookMeta {
  id: string
  label: string
  title: string
}

/** Recommended learning order: 必修一 → 必修三 → 选必一 ~ 四. */
export const TEXTBOOK_ORDER = [
  'pep-2019-b1',
  'pep-2019-b2',
  'pep-2019-b3',
  'pep-2019-x1',
  'pep-2019-x2',
  'pep-2019-x3',
  'pep-2019-x4',
] as const

const TEXTBOOK_LABELS: Record<string, string> = {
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

/** Short badge label like B1/X2 for compact UI. */
export function textbookBadge(textbookId: string): string {
  const match = /^pep-2019-([bx])(\d)$/.exec(textbookId)
  if (!match) return textbookId.slice(-2).toUpperCase()
  return `${match[1].toUpperCase()}${match[2]}`
}

/** Index of a textbook in the recommended order; unknown ids sort last. */
export function textbookOrderIndex(textbookId: string): number {
  const index = (TEXTBOOK_ORDER as readonly string[]).indexOf(textbookId)
  return index === -1 ? Number.MAX_SAFE_INTEGER : index
}
