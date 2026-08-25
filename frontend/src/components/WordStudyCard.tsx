import { EyeOutlined, SoundOutlined } from '@ant-design/icons'
import { Alert, Button, Tag } from 'antd'
import { useEffect, useRef, useState } from 'react'
import type {
  LearningExample,
  LearningMnemonic,
  LearningMorphology,
  LearningSessionItem,
  LearningSynonym,
  LearningWordFormType,
} from '../api/types'

interface WordStudyCardProps {
  item: LearningSessionItem
  /** 自测模式：开启后先隐藏释义/例句/词形，只保留词头、音标与构词线索 */
  selfTest?: boolean
  /** 自测模式下是否已揭示答案 */
  revealed?: boolean
  onReveal?: () => void
}

const formLabels: Record<LearningWordFormType, string> = {
  plural: '复数',
  third_person_singular: '第三人称单数',
  past_tense: '过去式',
  past_participle: '过去分词',
  present_participle: '现在分词',
  comparative: '比较级',
  superlative: '最高级',
}

const formOrder = Object.keys(formLabels) as LearningWordFormType[]

function HighlightedSentence({
  sentence,
  highlight,
}: {
  sentence: string
  highlight?: string
}) {
  if (!highlight) return <>{sentence}</>
  const escaped = highlight.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const parts = sentence.split(new RegExp(`(${escaped})`, 'gi'))
  return (
    <>
      {parts.map((part, index) =>
        part.toLowerCase() === highlight.toLowerCase() ? (
          <mark key={index} className="example-word-mark">
            {part}
          </mark>
        ) : (
          <span key={index}>{part}</span>
        ),
      )}
    </>
  )
}

const exampleSourceLabels: Record<LearningExample['source']['provider'], string> = {
  Tatoeba: 'Tatoeba',
  LLM: 'LLM 仿写',
  Exam: '中学考试真题',
}

function ExampleList({
  examples,
  highlight,
}: {
  examples: LearningExample[]
  highlight?: string
}) {
  if (examples.length === 0) return null

  const llmExamples = examples.filter((example) => example.source.provider === 'LLM')
  const examExamples = examples.filter((example) => example.source.provider === 'Exam')
  const otherExamples = examples.filter(
    (example) => example.source.provider !== 'LLM' && example.source.provider !== 'Exam',
  )

  const renderItem = (example: LearningExample) => (
    <li key={example.id}>
      <p lang="en">
        <HighlightedSentence sentence={example.sentence} highlight={highlight} />
      </p>
      {example.translationZh && <p>{example.translationZh}</p>}
      <cite>
        {example.source.provider === 'LLM' ? (
          <span>来源：{exampleSourceLabels.LLM}</span>
        ) : (
          <a href={example.source.url} target="_blank" rel="noreferrer">
            来源：{exampleSourceLabels[example.source.provider]}
          </a>
        )}
      </cite>
    </li>
  )

  return (
    <div className="example-groups">
      {llmExamples.length > 0 && (
        <div className="example-group">
          <p className="example-group-label">A · LLM仿写例句</p>
          <ul className="example-list">{llmExamples.map(renderItem)}</ul>
        </div>
      )}
      {examExamples.length > 0 && (
        <div className="example-group">
          <p className="example-group-label">B · 考试真题例句</p>
          <ul className="example-list">{examExamples.map(renderItem)}</ul>
        </div>
      )}
      {otherExamples.length > 0 && (
        <ul className="example-list">{otherExamples.map(renderItem)}</ul>
      )}
    </div>
  )
}

function MorphologySection({ morphology }: { morphology: LearningMorphology }) {
  return (
    <section className="detail-section" aria-labelledby="morphology-heading">
      <div className="detail-heading-row">
        <h2 id="morphology-heading">构词拆解</h2>
        {morphology.status === 'pending' && (
          <span className="pending-note">自动生成，待复核</span>
        )}
      </div>
      <div className="morphology-segmentation" lang="en">
        {morphology.segments.map((segment) => segment.part).join('·')}
      </div>
      <ul className="morphology-glosses">
        {morphology.segments.map((segment, index) => (
          <li key={`${segment.part}-${index}`}>
            <span className="morphology-part" lang="en">
              {segment.part}
            </span>
            <span className="morphology-gloss">{segment.glossZh ?? '—'}</span>
          </li>
        ))}
      </ul>
      {morphology.glossZh && <p className="morphology-meaning">{morphology.glossZh}</p>}
    </section>
  )
}

function MnemonicSection({ mnemonic }: { mnemonic: LearningMnemonic }) {
  return (
    <section className="detail-section" aria-labelledby="mnemonic-heading">
      <div className="detail-heading-row">
        <h2 id="mnemonic-heading">助记</h2>
        {mnemonic.status === 'pending' && (
          <span className="pending-note">自动生成，待复核</span>
        )}
      </div>
      <p className="mnemonic-text">{mnemonic.textZh}</p>
    </section>
  )
}

function SynonymSection({ synonyms, lemma }: { synonyms: LearningSynonym[]; lemma: string }) {
  return (
    <section className="detail-section" aria-labelledby="synonym-heading">
      <div className="detail-heading-row">
        <h2 id="synonym-heading">近义词辨析</h2>
        {synonyms.some((synonym) => synonym.status === 'pending') && (
          <span className="pending-note">人工整理，待复核</span>
        )}
      </div>
      <ul className="synonym-list">
        {synonyms.map((synonym) => (
          <li key={synonym.synonym} className="synonym-item">
            <p className="synonym-pair" lang="en">
              <span className="synonym-word">{lemma}</span>
              <span className="synonym-vs">vs</span>
              <span className="synonym-word">{synonym.synonym}</span>
            </p>
            <p className="synonym-distinction">{synonym.distinctionZh}</p>
          </li>
        ))}
      </ul>
    </section>
  )
}

function formatLastLearnedAt(value: string | null | undefined) {
  if (!value) return '从未学习'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date)
}

export function WordStudyCard({ item, selfTest = false, revealed = false, onReveal }: WordStudyCardProps) {
  const word = item.word
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const wordHeadingRef = useRef<HTMLHeadingElement | null>(null)
  const previousWordIdRef = useRef(word.id)
  const [audioError, setAudioError] = useState(false)
  const showLastLearnedAt = import.meta.env.DEV && 'lastLearnedAt' in word

  useEffect(() => {
    const audio = audioRef.current
    return () => {
      audio?.pause()
      if (audio) audio.currentTime = 0
    }
  }, [word.id])

  useEffect(() => {
    if (previousWordIdRef.current === word.id) return
    previousWordIdRef.current = word.id
    const heading = wordHeadingRef.current
    heading?.focus()
    heading?.scrollIntoView?.({
      block: 'start',
      behavior: window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
        ? 'auto'
        : 'smooth',
    })
  }, [word.id])

  async function playAudio() {
    if (!audioRef.current) return
    setAudioError(false)
    try {
      audioRef.current.currentTime = 0
      await audioRef.current.play()
    } catch {
      setAudioError(true)
    }
  }

  const showDetails = !selfTest || revealed
  const segmentation = word.morphology
    ? word.morphology.segments.map((segment) => segment.part).join('·')
    : null

  return (
    <article className="study-card" aria-labelledby="current-word">
      <div className="study-card-meta">
        <Tag color={item.type === 'review' ? 'orange' : 'green'}>
          {item.type === 'review' ? '复习' : '新词'}
        </Tag>
        <span>{word.unit.title}</span>
        {showLastLearnedAt && (
          <span className="word-last-learned" title="仅开发环境显示">
            上次学习：{formatLastLearnedAt(word.lastLearnedAt)}
          </span>
        )}
      </div>

      <div className="word-focus">
        <h1 id="current-word" ref={wordHeadingRef} lang="en" tabIndex={-1}>
          {word.lemma}
        </h1>
        {word.ipa && <p className="word-ipa">{word.ipa}</p>}
        {word.audioUrl && (
          <>
            <audio ref={audioRef} src={word.audioUrl} preload="none" />
            <Button
              className="audio-action"
              type="text"
              icon={<SoundOutlined />}
              onClick={playAudio}
              aria-label={`播放 ${word.lemma} 发音`}
            >
              听发音
            </Button>
          </>
        )}
      </div>

      {audioError && (
        <Alert
          className="audio-alert"
          type="warning"
          showIcon
          title="发音暂时无法播放"
        />
      )}

      {!showDetails ? (
        <div className="definition-area self-test-cover">
          {segmentation && (
            <p className="self-test-cue" lang="en">
              {segmentation}
            </p>
          )}
          <p className="self-test-hint">先在心里回忆词义，再揭示答案</p>
          <Button
            type="primary"
            icon={<EyeOutlined />}
            onClick={onReveal}
            aria-label="查看释义"
          >
            查看释义
          </Button>
        </div>
      ) : (
        <div className="definition-area revealed">
          {word.imageUrl && (
            <figure className="word-image-frame">
              <img
                src={word.imageUrl}
                alt={word.imageAlt ?? `学习单词 ${word.lemma} 的助记图`}
                loading="lazy"
              />
            </figure>
          )}
          <div className="word-details">
            <section className="sense-section" aria-labelledby="definition-heading">
              <h2 id="definition-heading">释义</h2>
              {word.senses.length > 0 ? (
                <ol className="sense-list">
                  {word.senses.map((sense) => {
                    const examples = word.examples.filter(
                      (example) => example.senseId === sense.id,
                    )
                    return (
                      <li key={sense.id}>
                        <div className="sense-definition">
                          <div className="sense-copy">
                            {sense.partOfSpeech && <span>{sense.partOfSpeech}</span>}
                            <p>{sense.definitionZh}</p>
                          </div>
                        </div>
                        <ExampleList
                          examples={examples}
                          highlight={word.lemma}
                        />
                      </li>
                    )
                  })}
                </ol>
              ) : word.definitions.length > 0 ? (
                <ol className="sense-list legacy-definitions">
                  {word.definitions.map((definition, index) => (
                    <li key={`${definition}-${index}`}>
                      <p>{definition}</p>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="details-empty">释义待补充</p>
              )}
            </section>

            {word.morphology && <MorphologySection morphology={word.morphology} />}
            {word.mnemonic && <MnemonicSection mnemonic={word.mnemonic} />}

            {word.examples.some((example) => example.senseId === null) && (
              <section className="detail-section" aria-labelledby="example-heading">
                <h2 id="example-heading">例句</h2>
                <ExampleList
                  examples={word.examples.filter((example) => example.senseId === null)}
                  highlight={word.lemma}
                />
              </section>
            )}

            <section className="detail-section" aria-labelledby="forms-heading">
              <div className="detail-heading-row">
                <h2 id="forms-heading">词形变化</h2>
                {word.forms.some((form) => form.status === 'pending') && (
                  <span className="pending-note">词形参考，待复核</span>
                )}
              </div>
              {word.forms.length > 0 ? (
                <dl className="form-grid">
                  {formOrder.flatMap((type) => {
                    const forms = word.forms.filter((form) => form.type === type)
                    if (forms.length === 0) return []
                    return [
                      <div className="form-item" key={type}>
                        <dt>{formLabels[type]}</dt>
                        <dd>
                          <span lang="en">{forms.map((form) => form.value).join(' / ')}</span>
                        </dd>
                        {forms.flatMap((form) => {
                          const formExamples = word.formExamples.filter(
                            (example) => example.form.toLowerCase() === form.value.toLowerCase(),
                          )
                          if (formExamples.length === 0) return []
                          return formExamples.map((example) => (
                            <dd className="form-example" key={example.source.sentenceId}>
                              <p lang="en">
                                <HighlightedSentence
                                  sentence={example.sentence}
                                  highlight={form.value}
                                />
                              </p>
                              {example.translationZh && <p>{example.translationZh}</p>}
                              <cite>
                                <a
                                  href={example.source.url}
                                  target="_blank"
                                  rel="noreferrer"
                                >
                                  来源：Tatoeba
                                </a>
                              </cite>
                            </dd>
                          ))
                        })}
                      </div>,
                    ]
                  })}
                </dl>
              ) : (
                <p className="details-empty">暂无词形变化</p>
              )}
            </section>

            {word.synonyms.length > 0 && (
              <SynonymSection synonyms={word.synonyms} lemma={word.lemma} />
            )}

            {word.relatedWords.length > 0 && (
              <section className="detail-section" aria-labelledby="related-heading">
                <div className="detail-heading-row">
                  <h2 id="related-heading">同根词</h2>
                </div>
                <ul className="related-list">
                  {word.relatedWords.map((related) => (
                    <li key={related.lemma} className="related-item">
                      <div className="related-head">
                        <span lang="en" className="related-lemma">
                          {related.lemma}
                        </span>
                        <span className="related-definition">{related.definitionZh}</span>
                      </div>
                      {related.sentence && (
                        <div className="related-example">
                          <p lang="en">
                            <HighlightedSentence
                              sentence={related.sentence}
                              highlight={related.lemma}
                            />
                          </p>
                          {related.translationZh && <p>{related.translationZh}</p>}
                        </div>
                      )}
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>
        </div>
      )}
    </article>
  )
}
