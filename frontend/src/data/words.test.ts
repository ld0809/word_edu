import { describe, expect, it } from 'vitest'
import type { ExampleSentence } from './types'
import { words } from './words'

describe('challenge sample data', () => {
  const word = words[0]

  it('contains exactly one independently structured sample', () => {
    expect(words).toHaveLength(1)
    expect(word).toMatchObject({
      lemma: 'challenge',
      textbook: {
        section: 'Reading and Thinking',
      },
      forms: {
        values: {
          plural: ['challenges'],
          pastTense: ['challenged'],
          pastParticiple: ['challenged'],
          presentParticiple: ['challenging'],
        },
      },
      dataStatus: 'sample',
      reviewedAt: null,
    })
  })

  it('keeps noun and verb senses separate and labels examples as original', () => {
    expect(word.senses.map((sense) => sense.partOfSpeech)).toEqual([
      'noun',
      'verb',
    ])
    expect(
      word.senses.flatMap((sense) => sense.examples).every(
        (example) => example.source === 'original',
      ),
    ).toBe(true)
  })

  it('models future expressions instead of a nonexistent future participle', () => {
    expect(word.futureExpressions.map((item) => item.form)).toEqual([
      'will challenge',
      'be going to challenge',
    ])
    expect(word.forms.values).not.toHaveProperty('futureParticiple')
  })

  it('associates auditable references without claiming completed review', () => {
    expect(word.references).toHaveLength(3)
    expect(word.references.every((reference) => !reference.url)).toBe(true)
    expect(
      word.references.every(
        (reference) => reference.verificationStatus === 'pending',
      ),
    ).toBe(true)

    const referenceIds = new Set(word.references.map((reference) => reference.id))
    const linkedSourceIds = [
      ...word.textbook.sourceIds,
      ...word.pronunciations.flatMap((item) => item.sourceIds),
      ...word.senses.flatMap((item) => item.sourceIds),
      ...word.forms.sourceIds,
      ...word.collocations.flatMap((item) => item.sourceIds),
      ...word.grammarNotes.flatMap((item) => item.sourceIds),
      ...word.senses.flatMap((sense) =>
        sense.examples.flatMap((example) =>
          example.source === 'textbook' ? example.sourceIds : [],
        ),
      ),
    ]
    expect(linkedSourceIds.every((sourceId) => referenceIds.has(sourceId))).toBe(
      true,
    )
  })

  it('contains no empty or whitespace-only form variants', () => {
    const variants = Object.values(word.forms.values).flat()
    expect(variants.length).toBeGreaterThan(0)
    expect(variants.every((variant) => variant.trim().length > 0)).toBe(true)
  })

  it('records the image license and disclosed modifications', () => {
    expect(word.image.credit).toMatchObject({
      title: 'Female student climbing.JPG',
      license: 'CC BY-SA 3.0',
      licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
      modifications: '由原图裁切并转码为 1600×1000 JPEG',
    })
  })

  it('requires textbook examples to reference an existing source', () => {
    const textbookExample: ExampleSentence = {
      english: 'The freshman challenge appears in the unit.',
      chinese: '该单元中出现了新生的挑战。',
      source: 'textbook',
      sourceIds: ['pep-b1-u1-reading'],
    }
    const referenceIds = new Set(word.references.map((reference) => reference.id))

    expect(
      textbookExample.sourceIds.every((sourceId) => referenceIds.has(sourceId)),
    ).toBe(true)
  })
})
