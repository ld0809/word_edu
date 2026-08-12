import type { WordEntry } from '../data/types'

function normalize(value: string) {
  return value.trim().toLocaleLowerCase()
}

function matchScore(entry: WordEntry, query: string) {
  const lemma = normalize(entry.lemma)
  const tags = entry.tags.map(normalize)

  if (lemma.startsWith(query)) return 1
  if (lemma.includes(query)) return 2
  if (tags.includes(query)) return 3
  if (tags.some((tag) => tag.includes(query))) return 4
  return null
}

export function searchWords(
  query: string,
  entries: readonly WordEntry[],
): WordEntry[] {
  const normalizedQuery = normalize(query)
  if (!normalizedQuery) return []

  const exactMatches = entries.filter(
    (entry) => normalize(entry.lemma) === normalizedQuery,
  )
  if (exactMatches.length > 0) return exactMatches

  return entries
    .map((entry, index) => ({
      entry,
      index,
      score: matchScore(entry, normalizedQuery),
    }))
    .filter(
      (result): result is typeof result & { score: number } =>
        result.score !== null,
    )
    .sort((left, right) => left.score - right.score || left.index - right.index)
    .map((result) => result.entry)
}
