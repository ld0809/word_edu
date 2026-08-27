export type LearningStage = 'elementary' | 'middle' | 'high'

export interface User {
  id: string
  email: string
  learningStage: LearningStage | null
  currentTextbookId: string | null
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
  provider: 'Tatoeba' | 'LLM' | 'Exam'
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

export interface LearningSynonym {
  synonym: string
  distinctionZh: string
  status: 'reviewed' | 'pending'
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
  /** AI 助记图 URL；网络搜索图与 SVG 插图已下线，无 AI 图时为 null */
  imageUrl: string | null
  imageAlt: string | null
  /** 构词拆解（词根词缀），缺失时为 null */
  morphology: LearningMorphology | null
  /** 中文助记，缺失时为 null */
  mnemonic: LearningMnemonic | null
  /** 词形例句（变形词的 Tatoeba 例句），可为空数组 */
  formExamples: LearningFormExample[]
  /** 同义词/近义词辨析（含中文用法区别），可为空数组 */
  synonyms: LearningSynonym[]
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

/* ---------- 教材总览（学习首页） ---------- */

export interface TextbookOverviewItem {
  id: string
  title: string
  label: string
  badge: string
  wordCount: number
  learnedCount: number
  percent: number
  availableNewWords: number
  dueReviews: number
  current: boolean
  status: 'learning' | 'in_progress' | 'not_started'
}

export interface TextbookOverview {
  currentTextbookId: string
  textbooks: TextbookOverviewItem[]
  nextTextbook: { id: string; label: string; availableNewWords: number } | null
  today: {
    learnedCount: number
    dueReviews: number
    newWords: number
  }
  streakDays: number
  dailyLearned: Array<{ day: string; count: number }>
}

export interface SetCurrentTextbookResponse {
  user: User
}

/* ---------- 公开词条（SEO 页面） ---------- */

export interface PublicTextbookSummary {
  id: string
  title: string
  label: string
  badge: string
  wordCount: number
  gradeGroupId: 'primary' | 'middle' | 'high'
  gradeGroupLabel: string
}

export interface PublicLanding {
  totalWords: number
  textbookCount: number
  textbooks: PublicTextbookSummary[]
}

export interface PublicWordSummary {
  id: string
  lemma: string
  ipa: string | null
  partOfSpeech: string | null
  definitionZh: string | null
}

export interface PublicWordListResponse {
  total: number
  page: number
  pageSize: number
  items: PublicWordSummary[]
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
  morphology: {
    segments: Array<{ part: string; glossZh: string | null }>
    glossZh: string | null
  } | null
  mnemonic: string | null
  /** AI 助记图 URL；网络搜索图与 SVG 插图已下线，无 AI 图时为 null */
  imageUrl: string | null
}

export interface PublicWordDetailResponse {
  word: PublicWordDetail
}

/* ---------- 管理数据看板 ---------- */

export interface AdminStatsKpi {
  dau: number
  wau: number
  mau: number
  sessionCompletionRate: number | null
}

export interface AdminStats {
  updatedAt: string
  kpi: AdminStatsKpi
  dauTrend: Array<{ date: string; count: number }>
  funnel: {
    registered: number
    stageSelected: number
    firstSessionStarted: number
    firstSessionCompleted: number
  }
  textbookDistribution: Array<{ textbook_id: string; learners: number }>
  feedbackByType: Array<{ issueType: string; open: number; resolved: number }>
  retention: Array<{
    cohort: string
    size: number
    d1: number
    d3: number
    d7: number
    d14: number
    d30: number
  }>
}
