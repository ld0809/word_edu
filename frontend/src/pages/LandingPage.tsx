import { ArrowRightOutlined, BookOutlined, FireOutlined } from '@ant-design/icons'
import { Button, Spin, Typography } from 'antd'
import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { PublicLanding, PublicTextbookSummary } from '../api/types'
import { useAuth } from '../auth/auth-context'
import { AppLogo } from '../components/AppLogo'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const features = [
  {
    title: '教材词汇全覆盖',
    detail: '人教版小学（2024 修订版与旧版）与高中英语教材共 14 册，按单元编排，与课堂进度同步。',
  },
  {
    title: '间隔重复记忆',
    detail: '按 1/3/7/14/30 天记忆曲线自动安排复习与新词，学过不忘。',
  },
  {
    title: '构词拆解助记',
    detail: '词根词缀拆解与中文助记，配合真题例句，理解式记单词。',
  },
]

const GRADE_GROUP_ORDER: PublicTextbookSummary['gradeGroupId'][] = [
  'primary-3',
  'primary-4',
  'primary-5',
  'primary-6',
  'high',
]

export function LandingPage() {
  useDocumentTitle('知词 · 英语单词学习，人教版小学与高中全覆盖')
  const { status } = useAuth()
  const [landing, setLanding] = useState<PublicLanding | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    api
      .getPublicLanding()
      .then((response) => {
        if (active) setLanding(response)
      })
      .catch(() => {
        // 落地页保持可用，统计加载失败不阻断
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const authenticated = status === 'authenticated'

  const booksByGrade = useMemo(() => {
    const groups: Record<PublicTextbookSummary['gradeGroupId'], PublicTextbookSummary[]> = {
      'primary-3': [],
      'primary-4': [],
      'primary-5': [],
      'primary-6': [],
      high: [],
    }
    for (const book of landing?.textbooks ?? []) {
      groups[book.gradeGroupId].push(book)
    }
    return GRADE_GROUP_ORDER.filter((grade) => groups[grade].length > 0).map((grade) => ({
      grade,
      label: groups[grade][0]?.gradeGroupLabel ?? '',
      books: groups[grade],
    }))
  }, [landing])

  return (
    <div className="landing-page">
      <header className="landing-header">
        <div className="landing-header-inner">
          <AppLogo />
          <nav className="landing-nav" aria-label="主导航">
            <Link to="/words">词库</Link>
            {authenticated ? (
              <Link to="/learn">进入学习</Link>
            ) : (
              <>
                <Link to="/login">登录</Link>
                <Button type="primary" href="/register">
                  免费注册
                </Button>
              </>
            )}
          </nav>
        </div>
      </header>

      <main>
        <section className="landing-hero">
          <h1>
            把英语单词
            <br />
            学进长期记忆
          </h1>
          <p className="landing-hero-sub">
            人教版小学与高中英语教材词汇全覆盖，间隔重复安排复习，构词拆解帮你理解式记忆。
          </p>
          <div className="landing-hero-actions">
            {authenticated ? (
              <Link to="/learn">
                <Button type="primary" size="large" iconPlacement="end" icon={<ArrowRightOutlined />}>
                  继续学习
                </Button>
              </Link>
            ) : (
              <Link to="/register">
                <Button type="primary" size="large" iconPlacement="end" icon={<ArrowRightOutlined />}>
                  免费开始学习
                </Button>
              </Link>
            )}
            <Link to="/words">
              <Button size="large">浏览词库</Button>
            </Link>
          </div>
          {loading ? (
            <Spin aria-label="加载词库统计" />
          ) : (
            landing && (
              <dl className="landing-stats">
                <div>
                  <dt>收录词条</dt>
                  <dd>{landing.totalWords.toLocaleString('zh-CN')}</dd>
                </div>
                <div>
                  <dt>教材册数</dt>
                  <dd>{landing.textbookCount}</dd>
                </div>
                <div>
                  <dt>记忆算法</dt>
                  <dd>间隔重复</dd>
                </div>
              </dl>
            )
          )}
        </section>

        {landing && booksByGrade.length > 0 && (
          <section className="landing-books" aria-labelledby="landing-books-title">
            <h2 id="landing-books-title">
              <BookOutlined aria-hidden="true" /> 按册学习
            </h2>
            <p className="landing-section-sub">
              每一册独立记录进度，随时切换，从任意一册开始。
            </p>
            {booksByGrade.map((group) => (
              <div key={group.grade} className="landing-book-group">
                <h3 className="landing-book-group-title">{group.label}</h3>
                <ul className="landing-book-grid">
                  {group.books.map((book) => (
                    <li key={book.id}>
                      <Link
                        to={`/words?textbookId=${encodeURIComponent(book.id)}`}
                        className="landing-book-card"
                      >
                        <span className="landing-book-badge">{book.badge}</span>
                        <strong>{book.label}</strong>
                        <small>{book.wordCount} 词</small>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </section>
        )}

        <section className="landing-features" aria-labelledby="landing-features-title">
          <h2 id="landing-features-title">
            <FireOutlined aria-hidden="true" /> 为什么选择知词
          </h2>
          <ul className="landing-feature-grid">
            {features.map((feature) => (
              <li key={feature.title}>
                <Typography.Title level={3}>{feature.title}</Typography.Title>
                <Typography.Paragraph type="secondary">
                  {feature.detail}
                </Typography.Paragraph>
              </li>
            ))}
          </ul>
        </section>

        <section className="landing-cta">
          <h2>现在开始，今天记住第一批单词</h2>
          <p>注册免费，注册后 3 步内开始第一次学习。</p>
          <Link to={authenticated ? '/learn' : '/register'}>
            <Button type="primary" size="large">
              {authenticated ? '进入学习首页' : '免费注册'}
            </Button>
          </Link>
        </section>
      </main>

      <footer className="landing-footer">
        <span>知词 · 英语单词学习</span>
        <nav aria-label="页脚导航">
          <Link to="/words">词库索引</Link>
        </nav>
      </footer>
    </div>
  )
}
