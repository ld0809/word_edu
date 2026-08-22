import { ArrowLeftOutlined, ArrowRightOutlined, CheckOutlined } from '@ant-design/icons'
import { Alert, Button, Progress, Spin } from 'antd'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, getSafeErrorMessage } from '../api/client'
import type { TextbookOverview } from '../api/types'
import { useAuth } from '../auth/auth-context'
import { AppLogo } from '../components/AppLogo'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const DEFAULT_TEXTBOOK_HINT = '大多数同学从必修一开始，也可以直接选择学校当前进度。'

export function BookOnboardingPage() {
  useDocumentTitle('选择教材 · 知词')
  const auth = useAuth()
  const navigate = useNavigate()
  const [overview, setOverview] = useState<TextbookOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    void api
      .getTextbookOverview()
      .then((response) => {
        if (!active) return
        setOverview(response)
        setSelectedId(
          (current) =>
            current ??
            response.textbooks.find((book) => book.current)?.id ??
            response.textbooks[0]?.id ??
            null,
        )
      })
      .catch((cause: unknown) => {
        if (active) setError(getSafeErrorMessage(cause, '教材列表加载失败，请稍后重试。'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  async function handleStart() {
    if (!selectedId) return
    setSaving(true)
    setError('')
    try {
      if (selectedId !== auth.user?.currentTextbookId) {
        await auth.setCurrentTextbook(selectedId)
      }
      navigate('/learn/session', { replace: true })
    } catch (cause) {
      setError(getSafeErrorMessage(cause, '教材保存失败，请稍后重试。'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="stage-page">
      <div className="stage-content book-onboarding-content">
        <AppLogo />
        <header className="stage-heading">
          <h1>你正在使用哪一册教材？</h1>
          <p>{DEFAULT_TEXTBOOK_HINT}</p>
        </header>

        <p className="onboarding-step" aria-label="引导进度">
          <span className="onboarding-step-dot done" /> 选择年级
          <span className="onboarding-step-sep" aria-hidden="true">—</span>
          <span className="onboarding-step-dot done" /> 选择教材
          <span className="onboarding-step-sep" aria-hidden="true">—</span>
          <span className="onboarding-step-dot" /> 开始第一组学习
        </p>

        {loading ? (
          <div className="content-state" role="status">
            <Spin size="large" />
            <span>正在加载教材</span>
          </div>
        ) : overview ? (
          <ul className="onboarding-book-list" role="radiogroup" aria-label="教材选择">
            {overview.textbooks.map((book) => {
              const selected = selectedId === book.id
              return (
                <li key={book.id}>
                  <button
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    className={`onboarding-book-option${selected ? ' selected' : ''}`}
                    onClick={() => setSelectedId(book.id)}
                  >
                    <span className="onboarding-book-badge">{book.badge}</span>
                    <span className="onboarding-book-copy">
                      <strong>{book.label}</strong>
                      <small>{book.wordCount} 词 · {book.title}</small>
                      {book.learnedCount > 0 && (
                        <Progress
                          percent={book.percent}
                          size="small"
                          showInfo={false}
                          strokeColor="#237a57"
                          aria-label={`${book.label}已有进度 ${book.percent}%`}
                        />
                      )}
                    </span>
                    {selected && (
                      <span className="onboarding-book-check" aria-hidden="true">
                        <CheckOutlined />
                      </span>
                    )}
                  </button>
                </li>
              )
            })}
          </ul>
        ) : (
          <Alert type="error" showIcon title={error || '教材列表加载失败。'} />
        )}

        <div className="stage-feedback" aria-live="polite">
          {error && !loading && <Alert type="error" showIcon title={error} />}
        </div>

        <Button
          className="stage-submit"
          type="primary"
          size="large"
          block
          iconPlacement="end"
          icon={<ArrowRightOutlined />}
          disabled={!selectedId || loading}
          loading={saving}
          onClick={handleStart}
        >
          开始第一组学习
        </Button>
        <Button
          type="text"
          block
          icon={<ArrowLeftOutlined aria-hidden="true" />}
          onClick={() => navigate('/learn')}
          style={{ marginTop: 8 }}
        >
          稍后再选，先看看学习首页
        </Button>
      </div>
    </main>
  )
}
