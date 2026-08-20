export type LearningStage = 'elementary' | 'middle' | 'high'

export interface User {
  id: string
  email: string
  learningStage: LearningStage | null
}

export interface AuthResponse {
  user: User
}

export interface VerificationCodeResponse {
  expiresInSeconds: number
  resendAfterSeconds: number
  developmentCode?: string
}

export interface LearningSense {
  id: number
  partOfSpeech: string
  definitionZh: string
}

export interface LearningExampleSource {
  provider: 'Tatoeba'
  sentenceId: number
  translationId: number | null
  owner: string | null
  license: string
  translationOwner: string | null
  translationLicense: string | null
  url: string
}

export interface LearningExample {
  id: number
  senseId: number | null
  sentence: string
  translationZh: string | null
  source: LearningExampleSource
}

export type LearningWordFormType =
  | 'plural'
  | 'third_person_singular'
  | 'past_tense'
  | 'past_participle'
  | 'present_participle'
  | 'comparative'
  | 'superlative'

export interface LearningWordForm {
  type: LearningWordFormType
  value: string
  status: 'reviewed' | 'pending'
}

export interface LearningMorphologySegment {
  part: string
  glossZh: string | null
}

export interface LearningMorphology {
  segments: LearningMorphologySegment[]
  glossZh: string | null
  status: 'reviewed' | 'pending'
}

export interface LearningMnemonic {
  textZh: string
  status: 'reviewed' | 'pending'
}

export interface LearningFormExample {
  form: string
  formType: string
  partOfSpeech: string | null
  sentence: string
  translationZh: string | null
  source: LearningExampleSource
}

export interface LearningRelatedWord {
  lemma: string
  definitionZh: string
  sentence: string | null
  translationZh: string | null
}

export interface LearningWord {
  id: string
  lemma: string
  unit: {
    id: string
    code: string
    title: string
  }
  ipa: string | null
  definitions: string[]
  senses: LearningSense[]
  examples: LearningExample[]
  forms: LearningWordForm[]
  audioUrl: string | null
  imageUrl: string
  imageAlt: string
  /** 构词拆解（词根词缀），缺失时为 null */
  morphology: LearningMorphology | null
  /** 中文助记，缺失时为 null */
  mnemonic: LearningMnemonic | null
  /** 词形例句（变形词的 Tatoeba 例句），可为空数组 */
  formExamples: LearningFormExample[]
  /** 同根词家族（共享词根的其它词条及例句），可为空数组 */
  relatedWords: LearningRelatedWord[]
  /** Present only in non-production API responses for local debugging. */
  lastLearnedAt?: string | null
}

export interface LearningSessionItem {
  position: number
  type: 'review' | 'new'
  recorded: boolean
  word: LearningWord
}

export interface LearningSession {
  sessionId: string
  currentIndex: number
  reviewCount: number
  newCount: number
  items: LearningSessionItem[]
}

export interface LearningRecordResponse {
  recordedAt?: string
  currentIndex: number
  completed: boolean
}

export type WordFeedbackIssueType =
  | 'image_mismatch'
  | 'definition_incomplete'
  | 'forms_incomplete'
  | 'example_error'

export type WordFeedbackStatus = 'open' | 'resolved'

export interface WordFeedbackItem {
  id: string
  wordId: string
  lemma: string
  issueType: WordFeedbackIssueType
  status: WordFeedbackStatus
  sessionId: string | null
  note: string | null
  createdAt: string
  resolvedAt: string | null
  reportCount: number
}

export interface WordFeedbackSummaryItem {
  wordId: string
  lemma: string
  issueType: WordFeedbackIssueType
  count: number
  latestCreatedAt: string
}

export interface CreateWordFeedbackItemResponse {
  id: string
  wordId: string
  lemma: string
  issueType: WordFeedbackIssueType
  status: 'open'
  sessionId: string | null
  note: string | null
  createdAt: string
}

export interface CreateWordFeedbackResponse {
  wordId: string
  lemma: string
  sessionId: string | null
  createdAt: string
  items: CreateWordFeedbackItemResponse[]
}

export interface ListWordFeedbackResponse {
  items: WordFeedbackItem[]
  summary: WordFeedbackSummaryItem[]
}
