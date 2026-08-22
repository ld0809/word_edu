import {
  ArrowRightOutlined,
  CheckCircleOutlined,
  FireOutlined,
  HomeOutlined,
  LogoutOutlined,
  ReloadOutlined,
  SwapOutlined,
} from '@ant-design/icons'
import { Alert, Avatar, Button, Dropdown, Progress, Result, Spin, Tag } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, getSafeErrorMessage } from '../api/client'
import type { TextbookOverview } from '../api/types'
import { useAuth } from '../auth/auth-context'
import { AppLogo } from '../components/AppLogo'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const FIRST_SESSION_KEY = 'zhici:first-session-done'

type PageStatus = 'loading' | 'ready' | 'error'

export function LearnHomePage() {
  useDocumentTitle('学习首页 · 知词')
  const auth = useAuth()
  const navigate = useNavigate()
  const [status, setStatus] = useState<PageStatus>('loading')
  const [overview, setOverview] = useState<TextbookOverview | null>(null)
  const [error, setError] = useState('')
  const [switchingBookId, setSwitchingBookId] = useState<string | null>(null)
  const [switchError, setSwitchError] = useState('')
  const firstSessionDone = localStorage.getItem(FIRST_SESSION_KEY) === '1'

  /** 拉取数据并写入终态；不在开头同步置 loading，避免 effect 内联 setState。 */
  const fetchOverview = useCallback(async () => {
    try {
      const response = await api.getTextbookOverview()
      setOverview(response)
      setError('')
      setStatus('ready')
    } catch (cause) {
      setError(getSafeErrorMessage(cause, '学习首页加载失败，请稍后重试。'))
      setStatus('error')
    }
  }, [])

  useEffect(() => {
    let active = true
    void api
      .getTextbookOverview()
      .then((response) => {
        if (!active) return
        setOverview(response)
        setStatus('ready')
      })
      .catch((cause: unknown) => {
        if (!active) return
        setError(getSafeErrorMessage(cause, '学习首页加载失败，请稍后重试。'))
        setStatus('error')
      })
    return () => {
      active = false
    }
  }, [])

  async function handleRetry() {
    setStatus('loading')
    await fetchOverview()
  }

  async function handleSwitchTextbook(textbookId: string) {
    setSwitchingBookId(textbookId)
    setSwitchError('')
    try {
      await auth.setCurrentTextbook(textbookId)
      await fetchOverview()
    } catch (cause) {
      setSwitchError(getSafeErrorMessage(cause, '教材切换失败，请稍后重试。'))
    } finally {
      setSwitchingBookId(null)
    }
  }

  function handleStartSession() {
    navigate('/learn/session')
  }

  const maxDaily = overview
    ? Math.max(1, ...overview.dailyLearned.map((item) => item.count))
    : 1

  return (
    <div className="learn-home-page">
      <header className="learn-header">
        <div className="learn-header-inner">
          <AppLogo />
          <div className="account-actions">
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
                    onClick: async () => {
                      try {
                        await auth.logout()
                      } catch {
                        // 退出失败静默处理，由 401 监听兜底
                      }
                    },
                  },
                ],
              }}
            >
              <Button type="text" className="account-menu-trigger" aria-label="账号菜单">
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

      <main className="learn-home-main">
        {status === 'loading' && (
          <div className="content-state" role="status" aria-live="polite">
            <Spin size="large" />
            <span>正在加载学习计划</span>
          </div>
        )}

        {status === 'error' && (
          <Result
            status="warning"
            title="暂时无法加载学习首页"
            subTitle={error}
            extra={
              <Button type="primary" icon={<ReloadOutlined />} onClick={handleRetry}>
                重新加载
              </Button>
            }
          />
        )}

        {switchError && (
          <Alert
            className="global-alert"
            type="error"
            showIcon
            closable
            title={switchError}
            onClose={() => setSwitchError('')}
          />
        )}

        {!firstSessionDone && status === 'ready' && (
          <Alert
            className="global-alert"
            type="info"
            showIcon
            closable
            title="新手提示：每组学习约 35 个词（10 新词 + 到期复习）"
            description="学习时打开「自测模式」先回忆再揭示答案，记忆效果更好。完成第一组学习后即可看到进度统计。"
            onClose={() => localStorage.setItem(FIRST_SESSION_KEY, '0')}
          />
        )}

        {status === 'ready' && overview && (
          <>
            <section className="learn-home-today" aria-labelledby="today-title">
              <div className="learn-home-today-copy">
                <span className="session-kicker">今日学习</span>
                <h1 id="today-title">
                  {overview.today.dueReviews + overview.today.newWords > 0
                    ? '今天有一组单词在等你'
                    : '今日学习已完成'}
                </h1>
                <p>
                  已学 <strong>{overview.today.learnedCount}</strong> 词 · 待复习{' '}
                  <strong>{overview.today.dueReviews}</strong> 词 · 可学新词{' '}
                  <strong>{overview.today.newWords}</strong> 词
                </p>
                <Button
                  type="primary"
                  size="large"
                  iconPlacement="end"
                  icon={<ArrowRightOutlined />}
                  disabled={overview.today.dueReviews + overview.today.newWords === 0}
                  onClick={handleStartSession}
                >
                  开始学习
                </Button>
              </div>
              <div className="learn-home-side">
                <div className="streak-card" aria-label="连续学习天数">
                  <FireOutlined aria-hidden="true" />
                  <strong>{overview.streakDays}</strong>
                  <span>天连续学习</span>
                </div>
                <div className="daily-chart" aria-label="最近 7 天学习词数">
                  {overview.dailyLearned.map((item) => (
                    <div key={item.day} className="daily-chart-column" title={`${item.day}：${item.count} 词`}>
                      <div
                        className="daily-chart-bar"
                        style={{ height: `${Math.round((item.count / maxDaily) * 100)}%` }}
                      />
                      <small>{item.day.slice(5)}</small>
                    </div>
                  ))}
                </div>
              </div>
            </section>

            <section className="learn-home-books" aria-labelledby="books-title">
              <h2 id="books-title">
                <HomeOutlined aria-hidden="true" /> 我的教材
              </h2>
              <ul className="book-grid">
                {overview.textbooks.map((book) => (
                  <li
                    key={book.id}
                    className={`book-card${book.current ? ' current' : ''}`}
                    aria-current={book.current ? 'true' : undefined}
                  >
                    <div className="book-card-head">
                      <span className="book-card-badge">{book.badge}</span>
                      <div>
                        <strong>{book.label}</strong>
                        <small>
                          {book.learnedCount} / {book.wordCount} 词
                        </small>
                      </div>
                      {book.current && <Tag color="green">学习中</Tag>}
                    </div>
                    <Progress
                      percent={book.percent}
                      size="small"
                      strokeColor="#237a57"
                      aria-label={`${book.label}进度 ${book.percent}%`}
                    />
                    <p className="book-card-meta">
                      {book.dueReviews > 0 && <span>待复习 {book.dueReviews}</span>}
                      {book.availableNewWords > 0 && <span>新词 {book.availableNewWords}</span>}
                      {book.dueReviews === 0 && book.availableNewWords === 0 && (
                        <span className="book-card-done">
                          <CheckCircleOutlined aria-hidden="true" /> 本册已学完
                        </span>
                      )}
                    </p>
                    <Button
                      block
                      type={book.current ? 'primary' : 'default'}
                      icon={<SwapOutlined />}
                      loading={switchingBookId === book.id}
                      disabled={book.current || switchingBookId !== null}
                      onClick={() => handleSwitchTextbook(book.id)}
                    >
                      {book.current ? '当前教材' : '切换到这一册'}
                    </Button>
                  </li>
                ))}
              </ul>
            </section>
          </>
        )}
      </main>
    </div>
  )
}
