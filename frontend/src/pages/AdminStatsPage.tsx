import { ReloadOutlined } from '@ant-design/icons'
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Input,
  Row,
  Spin,
  Statistic,
  Table,
  Tag,
  Typography,
} from 'antd'
import { useEffect, useState } from 'react'
import { api, getSafeErrorMessage } from '../api/client'
import type { AdminStats } from '../api/types'
import { AppLogo } from '../components/AppLogo'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const TOKEN_STORAGE_KEY = 'zhici:admin-token'

const FEEDBACK_TYPE_LABELS: Record<string, string> = {
  image_mismatch: '图片不符',
  definition_incomplete: '释义不全',
  forms_incomplete: '词形不全',
  example_error: '例句有误',
}

export function AdminStatsPage() {
  useDocumentTitle('运营数据看板 · 知词')
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY) ?? '')
  const [tokenInput, setTokenInput] = useState('')
  const [stats, setStats] = useState<AdminStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tokenless, setTokenless] = useState(false)

  useEffect(() => {
    let active = true
    void (async () => {
      try {
        const response = await api.getAdminStats(token || undefined)
        if (active) {
          setStats(response)
          setError('')
          setTokenless(!token)
        }
      } catch (cause) {
        if (active) {
          setStats(null)
          setTokenless(false)
          // 未携带令牌的首次探测失败属预期（生产环境要求令牌），不作为错误展示
          if (token) {
            setError(getSafeErrorMessage(cause, '看板加载失败，请检查管理令牌后重试。'))
          }
        }
      } finally {
        if (active) setLoading(false)
      }
    })()
    return () => {
      active = false
    }
  }, [token])

  function handleSaveToken() {
    const trimmed = tokenInput.trim()
    localStorage.setItem(TOKEN_STORAGE_KEY, trimmed)
    setError('')
    if (trimmed === token) {
      handleRefresh()
      return
    }
    setLoading(true)
    setToken(trimmed)
  }

  function handleRefresh() {
    setLoading(true)
    void (async () => {
      try {
        const response = await api.getAdminStats(token || undefined)
        setStats(response)
        setError('')
        setTokenless(!token)
      } catch (cause) {
        setError(getSafeErrorMessage(cause, '看板加载失败，请检查管理令牌后重试。'))
      } finally {
        setLoading(false)
      }
    })()
  }

  const maxDau = stats ? Math.max(1, ...stats.dauTrend.map((item) => item.count)) : 1

  return (
    <div className="admin-stats-page">
      <header className="learn-header">
        <div className="learn-header-inner">
          <AppLogo />
          <Typography.Text type="secondary">运营数据看板</Typography.Text>
        </div>
      </header>

      <main className="admin-stats-main">
        <Card className="admin-token-card" title="访问配置">
          {tokenless ? (
            <Alert
              type="success"
              showIcon
              title="当前环境未配置管理令牌，已直接加载看板数据（仅限开发环境）。"
            />
          ) : (
            <>
              <p className="admin-token-hint">
                看板数据来自 <code>/api/admin/stats</code>，需要服务端配置的管理令牌（环境变量{' '}
                <code>ADMIN_TOKEN</code>）。
              </p>
              <div className="admin-token-form">
                <Input.Password
                  placeholder="输入管理令牌"
                  value={tokenInput}
                  onChange={(event) => setTokenInput(event.target.value)}
                  onPressEnter={handleSaveToken}
                  aria-label="管理令牌"
                  style={{ maxWidth: 320 }}
                />
                <Button type="primary" onClick={handleSaveToken} loading={loading}>
                  查看数据
                </Button>
              </div>
            </>
          )}
          {stats && (
            <Button
              icon={<ReloadOutlined />}
              onClick={handleRefresh}
              aria-label="刷新数据"
              style={{ marginTop: 12 }}
            >
              刷新
            </Button>
          )}
          {error && (
            <Alert
              type="error"
              showIcon
              title={error}
              style={{ marginTop: 12 }}
              aria-live="polite"
            />
          )}
        </Card>

        {loading && !stats && (
          <div className="content-state" role="status">
            <Spin size="large" />
            <span>正在加载看板数据</span>
          </div>
        )}

        {stats && (
          <>
            <Row gutter={[16, 16]} className="admin-kpi-row">
              <Col xs={12} md={6}>
                <Card>
                  <Statistic title="日活（DAU）" value={stats.kpi.dau} />
                </Card>
              </Col>
              <Col xs={12} md={6}>
                <Card>
                  <Statistic title="周活（WAU）" value={stats.kpi.wau} />
                </Card>
              </Col>
              <Col xs={12} md={6}>
                <Card>
                  <Statistic title="月活（MAU）" value={stats.kpi.mau} />
                </Card>
              </Col>
              <Col xs={12} md={6}>
                <Card>
                  <Statistic
                    title="会话完成率"
                    value={stats.kpi.sessionCompletionRate ?? '-'}
                    suffix={stats.kpi.sessionCompletionRate == null ? '' : '%'}
                  />
                </Card>
              </Col>
            </Row>

            <Card title="DAU 趋势（近 14 天）" className="admin-section">
              <div className="admin-dau-chart" role="img" aria-label="近 14 天日活趋势柱状图">
                {stats.dauTrend.map((item) => (
                  <div
                    key={item.date}
                    className="admin-dau-column"
                    title={`${item.date}：${item.count}`}
                  >
                    <div
                      className="admin-dau-bar"
                      style={{ height: `${Math.round((item.count / maxDau) * 100)}%` }}
                    />
                    <small>{item.date.slice(5)}</small>
                  </div>
                ))}
              </div>
            </Card>

            <Card title="新用户转化漏斗" className="admin-section">
              <Descriptions
                bordered
                column={{ xs: 1, sm: 2, md: 4 }}
                size="small"
                items={[
                  { key: 'registered', label: '注册用户', children: stats.funnel.registered },
                  {
                    key: 'stage',
                    label: '完成选阶段',
                    children: stats.funnel.stageSelected,
                  },
                  {
                    key: 'started',
                    label: '开始首次学习',
                    children: stats.funnel.firstSessionStarted,
                  },
                  {
                    key: 'completed',
                    label: '完成首次学习',
                    children: stats.funnel.firstSessionCompleted,
                  },
                ]}
              />
              <p className="admin-funnel-note">
                首次学习完成率（注册 → 完成首次学习）：
                <strong>
                  {stats.funnel.registered > 0
                    ? Math.round((stats.funnel.firstSessionCompleted / stats.funnel.registered) * 100)
                    : 0}
                  %
                </strong>
                （Month 1 目标 ≥ 50%）
              </p>
            </Card>

            <Row gutter={[16, 16]} className="admin-section">
              <Col xs={24} md={12}>
                <Card title="在学教材分布" size="small">
                  {stats.textbookDistribution.length === 0 ? (
                    <Typography.Text type="secondary">暂无用户选册数据</Typography.Text>
                  ) : (
                    <ul className="admin-distribution">
                      {stats.textbookDistribution.map((item) => (
                        <li key={item.textbook_id}>
                          <span>{item.textbook_id}</span>
                          <Tag color="green">{item.learners} 人</Tag>
                        </li>
                      ))}
                    </ul>
                  )}
                </Card>
              </Col>
              <Col xs={24} md={12}>
                <Card title="词条反馈分布" size="small">
                  {stats.feedbackByType.length === 0 ? (
                    <Typography.Text type="secondary">暂无反馈</Typography.Text>
                  ) : (
                    <ul className="admin-distribution">
                      {stats.feedbackByType.map((item) => (
                        <li key={item.issueType}>
                          <span>{FEEDBACK_TYPE_LABELS[item.issueType] ?? item.issueType}</span>
                          <Tag color="orange">待处理 {item.open}</Tag>
                          <Tag>已处理 {item.resolved}</Tag>
                        </li>
                      ))}
                    </ul>
                  )}
                </Card>
              </Col>
            </Row>

            <Card title="注册周留存（近 60 天注册用户）" className="admin-section">
              <Table
                size="small"
                pagination={false}
                dataSource={stats.retention}
                rowKey="cohort"
                columns={[
                  { title: '注册周', dataIndex: 'cohort', key: 'cohort' },
                  { title: '注册数', dataIndex: 'size', key: 'size' },
                  {
                    title: 'D1',
                    key: 'd1',
                    render: (_, record) => `${record.d1}（${percent(record.d1, record.size)}）`,
                  },
                  {
                    title: 'D3',
                    key: 'd3',
                    render: (_, record) => `${record.d3}（${percent(record.d3, record.size)}）`,
                  },
                  {
                    title: 'D7',
                    key: 'd7',
                    render: (_, record) => `${record.d7}（${percent(record.d7, record.size)}）`,
                  },
                  {
                    title: 'D14',
                    key: 'd14',
                    render: (_, record) => `${record.d14}（${percent(record.d14, record.size)}）`,
                  },
                  {
                    title: 'D30',
                    key: 'd30',
                    render: (_, record) => `${record.d30}（${percent(record.d30, record.size)}）`,
                  },
                ]}
              />
            </Card>

            <p className="admin-updated">数据更新于 {stats.updatedAt}</p>
          </>
        )}
      </main>
    </div>
  )
}

function percent(value: number, total: number) {
  if (total <= 0) return '-'
  return `${Math.round((value / total) * 100)}%`
}
