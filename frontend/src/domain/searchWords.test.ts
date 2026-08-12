import { describe, expect, it } from 'vitest'
import { words } from '../data/words'
import type { WordEntry } from '../data/types'
import { searchWords } from './searchWords'

const challenge = words[0]

function entry(id: string, lemma: string): WordEntry {
  return { ...challenge, id, lemma }
}

describe('searchWords', () => {
  it('returns no results for an empty or whitespace-only query', () => {
    expect(searchWords('', words)).toEqual([])
    expect(searchWords('   ', words)).toEqual([])
  })

  it('returns all exact lemmas without mixing in partial matches', () => {
    const partial = entry('challenger', 'challenger')
    const exactOne = entry('challenge-one', 'challenge')
    const exactTwo = entry('challenge-two', 'Challenge')

    expect(
      searchWords(' challenge ', [partial, exactOne, exactTwo]).map(
        (result) => result.id,
      ),
    ).toEqual(['challenge-one', 'challenge-two'])
  })

  it('falls back to prefix and tag matches when no exact lemma exists', () => {
    const prefix = entry('challenger', 'challenger')
    const tagMatch = {
      ...entry('difficult', 'difficult'),
      tags: ['challenge'],
    }

    expect(
      searchWords('challeng', [tagMatch, prefix]).map((result) => result.id),
    ).toEqual(['challenger', 'difficult'])
  })
})
