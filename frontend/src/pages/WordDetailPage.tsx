import { LeftOutlined, SoundOutlined } from '@ant-design/icons'
import { Button, Empty, Spin, Tag } from 'antd'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, getSafeErrorMessage } from '../api/client'
import type { PublicWordDetail } from '../api/types'
import { useAuth } from '../auth/auth-context'
import { AppLogo } from '../components/AppLogo'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

/** Keep head meta in sync for SEO (SPA route; prerendered pages get static tags). */
function useWordMetaTags(word: PublicWordDetail | null) {
  useEffect(() => {
    if (!word) return
    const firstDefinition = word.definitions[0]?.definitionZh ?? ''
    const description = `${word.lemma}${word.ipa ? `（${word.ipa}）` : ''}：${firstDefinition}。人教版高中英语${word.textbookLabel}词汇详解，含释义、例句与构词拆解。`
    const created: HTMLMetaElement[] = []
    const setDescription = (name: string, content: string, attr: 'name' | 'property') => {
      let element = document.head.querySelector<HTMLMetaElement>(`meta[${attr}="${name}"]`)
      if (!element) {
        element = document.createElement('meta')
        element.setAttribute(attr, name)
        document.head.appendChild(element)
        created.push(element)
      }
      element.setAttribute('content', content)
    }
    setDescription('description', description, 'name')
    setDescription('og:title', `${word.lemma} · 知词高中英语词库`, 'property')
    setDescription('og:description', description, 'property')
    setDescription('og:type', 'article', 'property')
    return () => {
      for (const element of created) element.remove()
    }
  }, [word])
}

export function WordDetailPage() {
  const { wordId = '' } = useParams()
  const { status } = useAuth()
  const [data, setData] = useState<{
    wordId: string
    word?: PublicWordDetail
    error?: string
  } | null>(null)

  const loading = data?.wordId !== wordId
  const word = data?.wordId === wordId ? (data.word ?? null) : null
  const error = data?.wordId === wordId ? (data.error ?? '') : ''

  useDocumentTitle(
    word ? `${word.lemma} 是什么意思 · 知词高中英语词库` : '词条详情 · 知词',
  )
  useWordMetaTags(word)

  useEffect(() => {
    let active = true
    api
      .getPublicWord(wordId)
      .then((response) => {
        if (active) setData({ wordId, word: response.word })
      })
      .catch((cause: unknown) => {
        if (active) {
          setData({ wordId, error: getSafeErrorMessage(cause, '词条加载失败，请稍后重试。') })
        }
      })
    return () => {
      active = false
    }
  }, [wordId])

  const authenticated = status === 'authenticated'

  if (loading) {
    return (
      <div className="word-detail-page">
        <div className="content-state" role="status">
          <Spin size="large" />
          <span>正在加载词条</span>
        </div>
      </div>
    )
  }

  if (error || !word) {
    return (
      <div className="word-detail-page">
        <header className="words-index-header">
          <div className="words-index-header-inner">
            <AppLogo />
          </div>
        </header>
        <main className="word-detail-main">
          <Empty description={error || '词条不存在。'} style={{ marginTop: 64 }}>
            <Link to="/words">
              <Button icon={<LeftOutlined />}>返回词库索引</Button>
            </Link>
          </Empty>
        </main>
      </div>
    )
  }

  return (
    <div className="word-detail-page">
      <header className="words-index-header">
        <div className="words-index-header-inner">
          <AppLogo />
          <nav className="landing-nav" aria-label="主导航">
            <Link to="/words">词库</Link>
            {authenticated ? (
              <Link to="/learn">进入学习</Link>
            ) : (
              <Button type="primary" href="/register">
                免费注册
              </Button>
            )}
          </nav>
        </div>
      </header>

      <main className="word-detail-main">
        <nav className="word-detail-breadcrumb" aria-label="面包屑">
          <Link to="/">首页</Link>
          <span aria-hidden="true">/</span>
          <Link to="/words">词库</Link>
          <span aria-hidden="true">/</span>
          <Link to={`/words?textbookId=${encodeURIComponent(word.textbookId)}`}>
            {word.textbookLabel}
          </Link>
          <span aria-hidden="true">/</span>
          <span aria-current="page">{word.lemma}</span>
        </nav>

        <article className="word-detail-card">
          <header className="word-detail-head">
            <h1>{word.lemma}</h1>
            {word.ipa && (
              <span className="word-detail-ipa">
                /{word.ipa.replace(/^\/|\/$/g, '')}/
              </span>
            )}
            {word.ipa && (
              <span className="word-detail-ipa-audio" aria-hidden="true">
                <SoundOutlined />
              </span>
            )}
          </header>
          <p className="word-detail-meta">
            人教版{word.textbookLabel} · {word.unitTitle}
          </p>

          {word.definitions.length > 0 ? (
            <ol className="word-detail-definitions">
              {word.definitions.map((definition, index) => (
                <li key={index}>
                  <Tag className="word-index-pos">{definition.partOfSpeech}</Tag>
                  <span>{definition.definitionZh}</span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="word-detail-meta">释义整理中。</p>
          )}

          {word.morphology && word.morphology.segments.length > 0 && (
            <section className="word-detail-section" aria-labelledby="word-morphology">
              <h2 id="word-morphology">构词拆解</h2>
              <div className="word-detail-morphology">
                {word.morphology.segments.map((segment, index) => (
                  <span key={index} className="morphology-segment">
                    <strong>{segment.part}</strong>
                    {segment.glossZh && <small>{segment.glossZh}</small>}
                  </span>
                ))}
              </div>
              {word.morphology.glossZh && (
                <p className="word-detail-morphology-gloss">{word.morphology.glossZh}</p>
              )}
            </section>
          )}

          {word.mnemonic && (
            <section className="word-detail-section" aria-labelledby="word-mnemonic">
              <h2 id="word-mnemonic">助记</h2>
              <p className="word-detail-mnemonic">{word.mnemonic}</p>
            </section>
          )}

          {word.forms.length > 0 && (
            <section className="word-detail-section" aria-labelledby="word-forms">
              <h2 id="word-forms">词形变化</h2>
              <ul className="word-detail-forms">
                {word.forms.map((form, index) => (
                  <li key={index}>
                    <span>{form.value}</span>
                    <small>{form.type}</small>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {word.examples.length > 0 && (
            <section className="word-detail-section" aria-labelledby="word-examples">
              <h2 id="word-examples">例句</h2>
              <ul className="word-detail-examples">
                {word.examples.map((example, index) => (
                  <li key={index}>
                    <p>{example.sentence}</p>
                    {example.translationZh && <p className="example-translation">{example.translationZh}</p>}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </article>

        {!authenticated && (
          <aside className="word-detail-cta" aria-label="注册引导">
            <h2>把「{word.lemma}」安排进复习计划</h2>
            <p>
              注册知词后，系统会按间隔重复算法在 1/3/7/14/30 天后自动安排这个词的复习。
            </p>
            <Link to="/register">
              <Button type="primary" size="large">免费注册开始学习</Button>
            </Link>
          </aside>
        )}
      </main>
    </div>
  )
}
