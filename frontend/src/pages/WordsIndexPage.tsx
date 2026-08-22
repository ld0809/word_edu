import { SearchOutlined } from '@ant-design/icons'
import { Button, Empty, Input, Pagination, Segmented, Spin, Tag } from 'antd'
import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, getSafeErrorMessage } from '../api/client'
import type {
  PublicLanding,
  PublicWordListResponse,
} from '../api/types'
import { useAuth } from '../auth/auth-context'
import { AppLogo } from '../components/AppLogo'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const PAGE_SIZE = 60
const ALPHABET = 'abcdefghijklmnopqrstuvwxyz'.split('')

export function WordsIndexPage() {
  useDocumentTitle('高中英语词库索引 · 知词')
  const { status } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const textbookId = searchParams.get('textbookId') ?? ''
  const letter = (searchParams.get('letter') ?? '').toLowerCase()
  const q = searchParams.get('q') ?? ''
  const page = Number.parseInt(searchParams.get('page') ?? '1', 10) || 1

  const [landing, setLanding] = useState<PublicLanding | null>(null)
  const [data, setData] = useState<{
    key: string
    result?: PublicWordListResponse
    error?: string
  } | null>(null)
  const [searchInput, setSearchInput] = useState(q)

  const requestKey = `${textbookId}|${letter}|${q}|${page}`
  const loading = data?.key !== requestKey
  const result = data?.key === requestKey ? (data.result ?? null) : null
  const error = data?.key === requestKey ? (data.error ?? '') : ''

  useEffect(() => {
    let active = true
    api
      .getPublicLanding()
      .then((response) => {
        if (active) setLanding(response)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    api
      .listPublicWords({
        textbookId: textbookId || undefined,
        letter: letter || undefined,
        q: q || undefined,
        page,
        pageSize: PAGE_SIZE,
      })
      .then((response) => {
        if (active) setData({ key: requestKey, result: response })
      })
      .catch((cause: unknown) => {
        if (active) {
          setData({
            key: requestKey,
            error: getSafeErrorMessage(cause, '词库加载失败，请稍后重试。'),
          })
        }
      })
    return () => {
      active = false
    }
  }, [requestKey, textbookId, letter, q, page])

  const authenticated = status === 'authenticated'

  function updateParams(patch: Record<string, string | null>) {
    const next = new URLSearchParams(searchParams)
    for (const [key, value] of Object.entries(patch)) {
      if (value === null || value === '') next.delete(key)
      else next.set(key, value)
    }
    if (!('page' in patch)) next.delete('page')
    setSearchParams(next, { replace: false })
  }

  const textbookOptions = useMemo(() => {
    const options = [{ label: '全部教材', value: '' }]
    for (const book of landing?.textbooks ?? []) {
      options.push({ label: `${book.label}（${book.badge}）`, value: book.id })
    }
    return options
  }, [landing])

  const activeTextbook = landing?.textbooks.find((book) => book.id === textbookId)

  return (
    <div className="words-index-page">
      <header className="words-index-header">
        <div className="words-index-header-inner">
          <AppLogo />
          <nav className="landing-nav" aria-label="主导航">
            <Link to="/">首页</Link>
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

      <main className="words-index-main">
        <h1>
          {activeTextbook
            ? `${activeTextbook.label}词汇索引`
            : '高中英语词库索引'}
        </h1>
        <p className="words-index-sub">
          {activeTextbook
            ? `人教版${activeTextbook.label}共 ${activeTextbook.wordCount} 个词条，点击查看释义与例句。`
            : '人教版高中英语 7 册教材全部词条，可按教材与首字母筛选。'}
        </p>

        <div className="words-index-filters">
          <Segmented
            options={textbookOptions}
            value={textbookId}
            onChange={(value) => updateParams({ textbookId: String(value) })}
            aria-label="教材筛选"
          />
          <Input
            allowClear
            prefix={<SearchOutlined aria-hidden="true" />}
            placeholder="搜索单词（前缀匹配）"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            onPressEnter={() => updateParams({ q: searchInput.trim() })}
            onBlur={() => {
              if (searchInput.trim() !== q) updateParams({ q: searchInput.trim() })
            }}
            aria-label="搜索单词"
            style={{ maxWidth: 260 }}
          />
        </div>

        <div className="words-index-letters" role="group" aria-label="首字母筛选">
          <button
            type="button"
            className={`letter-chip${letter === '' ? ' active' : ''}`}
            onClick={() => updateParams({ letter: null })}
          >
            全部
          </button>
          {ALPHABET.map((char) => (
            <button
              key={char}
              type="button"
              className={`letter-chip${letter === char ? ' active' : ''}`}
              onClick={() => updateParams({ letter: char })}
            >
              {char.toUpperCase()}
            </button>
          ))}
        </div>

        {error && <p className="words-index-error" role="alert">{error}</p>}

        {loading ? (
          <div className="content-state" role="status">
            <Spin size="large" />
            <span>正在加载词条</span>
          </div>
        ) : result && result.items.length > 0 ? (
          <>
            <p className="words-index-count">
              共 <strong>{result.total.toLocaleString('zh-CN')}</strong> 个词条
              {q ? `（前缀 “${q}”）` : ''}
            </p>
            <ul className="words-index-grid">
              {result.items.map((word) => (
                <li key={word.id}>
                  <Link to={`/words/${encodeURIComponent(word.id)}`} className="word-index-card">
                    <strong className="word-index-lemma">{word.lemma}</strong>
                    {word.ipa && <span className="word-index-ipa">{word.ipa}</span>}
                    {word.partOfSpeech && <Tag className="word-index-pos">{word.partOfSpeech}</Tag>}
                    {word.definitionZh && (
                      <span className="word-index-definition">{word.definitionZh}</span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
            <Pagination
              current={result.page}
              pageSize={result.pageSize}
              total={result.total}
              showSizeChanger={false}
              onChange={(nextPage) => updateParams({ page: String(nextPage) })}
              aria-label="分页"
              style={{ marginTop: 24, justifyContent: 'center' }}
            />
          </>
        ) : (
          <Empty description="没有匹配的词条，试试其它筛选条件。" style={{ marginTop: 48 }} />
        )}

        {!authenticated && (
          <section className="words-index-cta">
            <h2>想按记忆曲线学习这些词？</h2>
            <p>注册知词，系统会按 1/3/7/14/30 天间隔重复为你安排复习与新词。</p>
            <Link to="/register">
              <Button type="primary" size="large">免费注册</Button>
            </Link>
          </section>
        )}
      </main>
    </div>
  )
}
