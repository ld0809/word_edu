import { SoundOutlined } from '@ant-design/icons'
import { Alert, Button, Tag } from 'antd'
import { useEffect, useRef, useState } from 'react'
import type {
  LearningExample,
  LearningSessionItem,
  LearningWordFormType,
} from '../api/types'

interface WordStudyCardProps {
  item: LearningSessionItem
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

function ExampleList({ examples }: { examples: LearningExample[] }) {
  if (examples.length === 0) return null

  return (
    <ul className="example-list">
      {examples.map((example) => (
        <li key={example.id}>
          <p lang="en">{example.sentence}</p>
          {example.translationZh && <p>{example.translationZh}</p>}
          <cite>
            <a href={example.source.url} target="_blank" rel="noreferrer">
              来源：Tatoeba
            </a>
          </cite>
        </li>
      ))}
    </ul>
  )
}

function svgFallbackUrl(wordId: string) {
  return `/images/words/${encodeURIComponent(wordId)}.svg`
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

export function WordStudyCard({ item }: WordStudyCardProps) {
  const word = item.word
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const wordHeadingRef = useRef<HTMLHeadingElement | null>(null)
  const previousWordIdRef = useRef(word.id)
  const [audioError, setAudioError] = useState(false)
  const [imageUrl, setImageUrl] = useState(word.imageUrl)
  const [previousImageState, setPreviousImageState] = useState({ id: word.id, url: word.imageUrl })
  const showLastLearnedAt = import.meta.env.DEV && 'lastLearnedAt' in word

  useEffect(() => {
    const audio = audioRef.current
    return () => {
      audio?.pause()
      if (audio) audio.currentTime = 0
    }
  }, [word.id])

  if (previousImageState.id !== word.id || previousImageState.url !== word.imageUrl) {
    setPreviousImageState({ id: word.id, url: word.imageUrl })
    setImageUrl(word.imageUrl)
  }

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

  function handleImageError() {
    const fallback = svgFallbackUrl(word.id)
    if (imageUrl === fallback) return
    setImageUrl(fallback)
  }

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
        <div className="word-image-frame">
          <img
            className="word-image"
            src={imageUrl}
            alt={word.imageAlt}
            onError={handleImageError}
          />
        </div>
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

      <div className="definition-area revealed">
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
                        <ExampleList examples={examples} />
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

            {word.examples.some((example) => example.senseId === null) && (
              <section className="detail-section" aria-labelledby="example-heading">
                <h2 id="example-heading">例句</h2>
                <ExampleList
                  examples={word.examples.filter((example) => example.senseId === null)}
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
                      </div>,
                    ]
                  })}
                </dl>
              ) : (
                <p className="details-empty">暂无词形变化</p>
              )}
            </section>
          </div>
      </div>
    </article>
  )
}
