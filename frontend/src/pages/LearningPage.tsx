import {
  ArrowLeftOutlined,
  LeftOutlined,
  LogoutOutlined,
  ReloadOutlined,
  RightOutlined,
  TrophyOutlined,
} from '@ant-design/icons'
import { Alert, Avatar, Button, Dropdown, Progress, Result, Spin, Switch, Tag } from 'antd'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError, api, getSafeErrorMessage } from '../api/client'
import type { LearningSession } from '../api/types'
import { useAuth } from '../auth/auth-context'
import { AppLogo } from '../components/AppLogo'
import { WordFeedbackButton } from '../components/WordFeedbackButton'
import { WordStudyCard } from '../components/WordStudyCard'
import { useDocumentTitle } from '../hooks/useDocumentTitle'
import { extractNoWordsDetails, type NoWordsDetails } from '../utils/no-words'

type PageStatus = 'loading' | 'ready' | 'error' | 'empty' | 'completed'

const FIRST_SESSION_KEY = 'zhici:first-session-done'

function clampIndex(index: number, itemCount: number) {
  if (itemCount === 0) return 0
  return Math.max(0, Math.min(index, itemCount - 1))
}

function learningLoadFailureStatus(error: unknown): PageStatus {
  return error instanceof ApiError && error.code === 'NO_WORDS_AVAILABLE'
    ? 'empty'
    : 'error'
}

export function LearningPage() {
  const auth = useAuth()
  const navigate = useNavigate()
  const [status, setStatus] = useState<PageStatus>('loading')
  const [session, setSession] = useState<LearningSession | null>(null)
  const [currentIndex, setCurrentIndex] = useState(0)
  const [recordedWordIds, setRecordedWordIds] = useState<Set<string>>(new Set())
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [logoutError, setLogoutError] = useState('')
  const [loggingOut, setLoggingOut] = useState(false)
  const [selfTestEnabled, setSelfTestEnabled] = useState(false)
  const [noWordsDetails, setNoWordsDetails] = useState<NoWordsDetails | null>(null)
  const [switchingBook, setSwitchingBook] = useState(false)
  const [celebrated, setCelebrated] = useState(() => localStorage.getItem(FIRST_SESSION_KEY) === '1')
  // 揭示状态按词 ID 记录：换词后自动回到未揭示，无需 effect 重置
  const [revealedWordId, setRevealedWordId] = useState<string | null>(null)
  const currentItem = session?.items[currentIndex]
  const revealed = currentItem ? revealedWordId === currentItem.word.id : false

  useDocumentTitle(
    status === 'completed'
      ? '学习完成 · 知词'
      : currentItem
        ? `${currentItem.word.lemma} · 知词`
        : '单词学习 · 知词',
  )

  const applySession = useCallback((response: LearningSession) => {
    setSession(response)
    setCurrentIndex(clampIndex(response.currentIndex, response.items.length))
    setRecordedWordIds(
      new Set(response.items.filter((item) => item.recorded).map((item) => item.word.id)),
    )
    setStatus(response.items.length > 0 ? 'ready' : 'empty')
  }, [])

  const loadSession = useCallback(async () => {
    setStatus('loading')
    setSaveError('')
    setNoWordsDetails(null)
    try {
      const response = await api.getLearningSession()
      applySession(response)
    } catch (error) {
      setNoWordsDetails(extractNoWordsDetails(error))
      setStatus(learningLoadFailureStatus(error))
    }
  }, [applySession])

  useEffect(() => {
    let active = true
    void api
      .getLearningSession()
      .then((response) => {
        if (active) applySession(response)
      })
      .catch((error: unknown) => {
        if (active) {
          setNoWordsDetails(extractNoWordsDetails(error))
          setStatus(learningLoadFailureStatus(error))
        }
      })
    return () => {
      active = false
    }
  }, [applySession])

  const progressPercent = useMemo(() => {
    if (!session?.items.length) return 0
    return Math.round(((currentIndex + 1) / session.items.length) * 100)
  }, [currentIndex, session])

  function handleSelfTestChange(checked: boolean) {
    setSelfTestEnabled(checked)
    setRevealedWordId(null)
    if (currentItem) {
      // 埋点失败不影响使用
      void api.reportSelfTestToggled(currentItem.word.id, checked).catch(() => {})
    }
  }

  function moveForward() {
    if (!session) return
    if (currentIndex >= session.items.length - 1) {
      setStatus('completed')
      localStorage.setItem(FIRST_SESSION_KEY, '1')
      setCelebrated(true)
      return
    }
    setCurrentIndex((index) => index + 1)
    setSaveError('')
  }

  async function recordAndAdvance() {
    if (!session || !currentItem || saving) return
    if (currentItem.recorded || recordedWordIds.has(currentItem.word.id)) {
      moveForward()
      return
    }

    setSaving(true)
    setSaveError('')
    try {
      const response = await api.recordLearning(
        session.sessionId,
        currentItem.word.id,
      )
      setRecordedWordIds((current) => {
        const next = new Set(current)
        next.add(currentItem.word.id)
        return next
      })
      if (response.completed || currentIndex >= session.items.length - 1) {
        setStatus('completed')
        localStorage.setItem(FIRST_SESSION_KEY, '1')
        setCelebrated(true)
      } else {
        const nextIndex =
          Number.isInteger(response.currentIndex) && response.currentIndex > currentIndex
            ? response.currentIndex
            : currentIndex + 1
        setCurrentIndex(clampIndex(nextIndex, session.items.length))
      }
    } catch (error) {
      setSaveError(
        getSafeErrorMessage(error, '学习记录保存失败，请重试。'),
      )
    } finally {
      setSaving(false)
    }
  }

  async function handleLogout() {
    setLoggingOut(true)
    setLogoutError('')
    try {
      await auth.logout()
    } catch (error) {
      setLogoutError(getSafeErrorMessage(error, '退出失败，请稍后重试。'))
    } finally {
      setLoggingOut(false)
    }
  }

  return (
    <div className="learn-page">
      <header className="learn-header">
        <div className="learn-header-inner">
          <AppLogo />
          <div className="account-actions">
            <Link to="/learn" className="back-home-link">
              <Button type="text" icon={<ArrowLeftOutlined aria-hidden="true" />}>
                学习首页
              </Button>
            </Link>
            <Dropdown
              trigger={['click']}
              menu={{
                items: [
                  {
                    key: 'email',
                    label: auth.user?.email ?? '',
                    disabled: true,
                    className: 'account-menu-email',
                  },
                  { type: 'divider' },
                  {
                    key: 'logout',
                    label: '退出账号',
                    icon: <LogoutOutlined />,
                    danger: true,
                    onClick: handleLogout,
                  },
                ],
              }}
            >
              <Button
                type="text"
                className="account-menu-trigger"
                loading={loggingOut}
                aria-label="账号菜单"
              >
                <Avatar
                  size={26}
                  aria-hidden="true"
                  style={{ backgroundColor: '#237a57', fontSize: 13 }}
                >
                  {auth.user?.email?.trim().charAt(0).toUpperCase() ?? '知'}
                </Avatar>
              </Button>
            </Dropdown>
          </div>
        </div>
      </header>

      {logoutError && (
        <Alert
          className="global-alert"
          type="error"
          showIcon
          closable
          title={logoutError}
          onClose={() => setLogoutError('')}
        />
      )}

      <main className="learning-main">
        {status === 'loading' && (
          <div className="content-state" role="status" aria-live="polite">
            <Spin size="large" />
            <span>正在安排本次学习</span>
          </div>
        )}

        {status === 'error' && (
          <Result
            status="warning"
            title="暂时无法加载学习内容"
            subTitle="请检查网络连接后重新加载。"
            extra={
              <Button
                type="primary"
                icon={<ReloadOutlined />}
                onClick={loadSession}
                aria-label="重新加载"
              >
                重新加载
              </Button>
            }
          />
        )}

        {status === 'empty' && (
          <Result
            status="info"
            title={
              noWordsDetails?.nextTextbookId
                ? `${noWordsDetails.textbookLabel ?? '当前教材'}已学完`
                : '今天没有待学习的单词'
            }
            subTitle={
              noWordsDetails?.nextTextbookId
                ? `恭喜学完本册！接下来可以切换到《${noWordsDetails.nextTextbookLabel ?? '下一册'}》继续学习新词。`
                : '稍后回来，系统会根据学习记录安排复习。'
            }
            extra={
              noWordsDetails?.nextTextbookId ? (
                <Button
                  type="primary"
                  loading={switchingBook}
                  onClick={async () => {
                    setSwitchingBook(true)
                    try {
                      await auth.setCurrentTextbook(noWordsDetails.nextTextbookId!)
                      navigate('/learn', { replace: true })
                    } catch (error) {
                      setSaveError(getSafeErrorMessage(error, '教材切换失败，请重试。'))
                    } finally {
                      setSwitchingBook(false)
                    }
                  }}
                >
                  切换到《{noWordsDetails.nextTextbookLabel ?? '下一册'}》
                </Button>
              ) : (
                <Button
                  icon={<ReloadOutlined />}
                  onClick={loadSession}
                  aria-label="刷新学习计划"
                >
                  刷新学习计划
                </Button>
              )
            }
          />
        )}

        {status === 'completed' && (
          <Result
            icon={<TrophyOutlined aria-hidden="true" style={{ color: '#237a57' }} />}
            status="success"
            title={celebrated ? '本次学习已完成' : '第一组单词学完，太棒了！'}
            subTitle={
              celebrated
                ? '学习记录已保存，下一次会按复习节奏重新安排。'
                : '你已经迈出最重要的一步。复习节奏（1/3/7/14/30 天）已排好，明天回来继续。'
            }
            extra={
              <>
                <Button
                  type="primary"
                  icon={<ReloadOutlined />}
                  onClick={loadSession}
                  aria-label="再学一组"
                >
                  再学一组
                </Button>
                <Button onClick={() => navigate('/learn')}>返回学习首页</Button>
              </>
            }
          />
        )}

        {status === 'ready' && session && currentItem && (
          <div className={`learning-workspace${saveError ? ' has-save-error' : ''}`}>
            <section className="session-overview" aria-label="本次学习进度">
              <div className="session-title-row">
                <div>
                  <span className="session-kicker">今日学习</span>
                  <strong>
                    {currentIndex + 1} / {session.items.length}
                  </strong>
                </div>
                <div className="session-counts">
                  <Tag color="orange">复习 {session.reviewCount}</Tag>
                  <Tag color="green">新词 {session.newCount}</Tag>
                </div>
              </div>
              <Progress
                percent={progressPercent}
                showInfo={false}
                strokeColor="#237a57"
                railColor="#e6ebe8"
                aria-label={`学习进度 ${currentIndex + 1} / ${session.items.length}`}
              />
              {session.items.length - currentIndex - 1 > 0 && (
                <p className="session-hint">
                  今天还剩 {session.items.length - currentIndex - 1} 个单词
                </p>
              )}
            </section>

            <p className="sr-only" role="status" aria-live="polite">
              正在学习 {currentItem.word.lemma}，第 {currentIndex + 1} 个，共{' '}
              {session.items.length} 个
            </p>

            <div className="word-feedback-row">
              <WordFeedbackButton
                wordId={currentItem.word.id}
                lemma={currentItem.word.lemma}
                sessionId={session.sessionId}
              />
            </div>

            <div className="self-test-row">
              <Switch
                size="small"
                checked={selfTestEnabled}
                onChange={handleSelfTestChange}
                aria-label="自测模式"
              />
              <span className="self-test-label">自测模式</span>
              <span className="self-test-desc">先回忆词义，再揭示答案，记得更牢</span>
            </div>

            <WordStudyCard
              item={currentItem}
              selfTest={selfTestEnabled}
              revealed={revealed}
              onReveal={() => setRevealedWordId(currentItem.word.id)}
            />

            <nav className="study-navigation" aria-label="单词学习导航">
              {saveError && (
                <Alert
                  className="save-alert"
                  type="error"
                  showIcon
                  title={saveError}
                  action={
                    <Button size="small" danger onClick={recordAndAdvance}>
                      重试保存
                    </Button>
                  }
                />
              )}
              <div className="study-navigation-inner">
                <Button
                  size="large"
                  icon={<LeftOutlined />}
                  disabled={currentIndex === 0 || saving}
                  aria-label="上一个单词"
                  onClick={() => {
                    setCurrentIndex((index) => Math.max(0, index - 1))
                    setSaveError('')
                  }}
                >
                  上一个单词
                </Button>
                <Button
                  type="primary"
                  size="large"
                  iconPlacement="end"
                  icon={<RightOutlined />}
                  loading={saving}
                  disabled={saving}
                  aria-label={
                    saving
                      ? '正在保存学习记录'
                      : currentIndex === session.items.length - 1
                        ? '完成本次学习'
                        : '下一个单词'
                  }
                  onClick={recordAndAdvance}
                >
                  {currentIndex === session.items.length - 1
                    ? '完成本次学习'
                    : '下一个单词'}
                </Button>
              </div>
            </nav>
          </div>
        )}
      </main>
    </div>
  )
}
