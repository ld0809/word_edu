export type PronunciationVariant = 'UK' | 'US'
export type LearningStatus = 'unlearned' | 'learning' | 'mastered'
export type DataStatus = 'sample' | 'reviewed'
export type VerificationStatus = 'pending' | 'reviewed'
export type WordFormKey =
  | 'base'
  | 'plural'
  | 'thirdPersonSingular'
  | 'pastTense'
  | 'pastParticiple'
  | 'presentParticiple'

export interface SourceReference {
  id: string
  type: 'textbook' | 'dictionary' | 'grammar'
  title: string
  citation: string
  verificationStatus: VerificationStatus
  note?: string
  url?: string
}

export interface TextbookLocation {
  publisher: string
  edition: string
  volume: string
  unit: string
  section: string
  sourceIds: string[]
}

export interface Pronunciation {
  variant: PronunciationVariant
  ipa: string
  speechLocale: 'en-GB' | 'en-US'
  sourceIds: string[]
}

interface ExampleSentenceBase {
  english: string
  chinese: string
}

export interface OriginalExampleSentence extends ExampleSentenceBase {
  source: 'original'
  sourceIds?: never
}

export interface TextbookExampleSentence extends ExampleSentenceBase {
  source: 'textbook'
  sourceIds: string[]
}

export type ExampleSentence =
  | OriginalExampleSentence
  | TextbookExampleSentence

export interface WordSense {
  id: string
  partOfSpeech: 'noun' | 'verb' | 'adjective' | 'adverb' | 'other'
  partOfSpeechLabel: string
  definitions: string[]
  examples: ExampleSentence[]
  sourceIds: string[]
}

export interface WordForms {
  values: Partial<Record<WordFormKey, string[]>> & { base: string[] }
  sourceIds: string[]
}

export interface FutureExpression {
  form: string
  label: string
  explanation: string
  example: ExampleSentence
  sourceIds: string[]
}

export interface ImageCredit {
  title: string
  author: string
  license: string
  licenseUrl: string
  sourceUrl: string
  modifications: string
}

export interface WordImage {
  src: string
  alt: string
  credit: ImageCredit
}

export interface Collocation {
  phrase: string
  meaning: string
  sourceIds: string[]
}

export interface GrammarNote {
  text: string
  sourceIds: string[]
}

export interface DerivedWord {
  word: string
  partOfSpeech: string
  status: 'pending' | 'reviewed'
}

export interface WordEntry {
  id: string
  lemma: string
  textbook: TextbookLocation
  pronunciations: Pronunciation[]
  senses: WordSense[]
  forms: WordForms
  futureExpressions: FutureExpression[]
  image: WordImage
  collocations: Collocation[]
  grammarNotes: GrammarNote[]
  derivedWords: DerivedWord[]
  tags: string[]
  references: SourceReference[]
  dataStatus: DataStatus
  reviewedAt: string | null
}
