import {
  BookOutlined,
  ExperimentOutlined,
  RocketOutlined,
} from '@ant-design/icons'
import { Alert, Button, Radio, Typography } from 'antd'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getSafeErrorMessage } from '../api/client'
import type { LearningStage } from '../api/types'
import { useAuth } from '../auth/auth-context'
import { AppLogo } from '../components/AppLogo'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

const stages = [
  {
    value: 'elementary' as const,
    title: '小学',
    detail: '人教版小学英语词汇（三至六年级）',
    icon: <BookOutlined aria-hidden="true" />,
  },
  {
    value: 'middle' as const,
    title: '初中',
    detail: '核心词汇与语法积累',
    icon: <ExperimentOutlined aria-hidden="true" />,
  },
  {
    value: 'high' as const,
    title: '高中',
    detail: '人教版高中英语必修与选择性必修共 7 册',
    icon: <RocketOutlined aria-hidden="true" />,
  },
]

const SUPPORTED_STAGES: LearningStage[] = ['elementary', 'high']

export function StageSelectionPage() {
  useDocumentTitle('选择学习阶段 · 知词')
  const auth = useAuth()
  const navigate = useNavigate()
  const [selectedStage, setSelectedStage] = useState<LearningStage | null>(null)
  const [errorMessage, setErrorMessage] = useState('')
  const [saving, setSaving] = useState(false)
  const isUnsupported =
    selectedStage !== null && !SUPPORTED_STAGES.includes(selectedStage)

  async function handleContinue() {
    if (selectedStage === null || !SUPPORTED_STAGES.includes(selectedStage)) return
    setSaving(true)
    setErrorMessage('')
    try {
      await auth.updateStage(selectedStage)
      navigate('/onboarding/book', { replace: true })
    } catch (error) {
      setErrorMessage(
        getSafeErrorMessage(error, '学习阶段保存失败，请稍后重试。'),
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="stage-page">
      <div className="stage-content">
        <AppLogo />
        <header className="stage-heading">
          <Typography.Title level={1}>选择你的学习阶段</Typography.Title>
          <Typography.Paragraph type="secondary">
            我们会按阶段安排词汇内容，当前账号仅需选择一次。
          </Typography.Paragraph>
        </header>

        <Radio.Group
          className="stage-options"
          value={selectedStage}
          onChange={(event) => {
            setSelectedStage(event.target.value as LearningStage)
            setErrorMessage('')
          }}
          aria-label="学习阶段"
        >
          {stages.map((stage) => (
            <Radio
              className={`stage-option${selectedStage === stage.value ? ' selected' : ''}`}
              key={stage.value}
              value={stage.value}
            >
              <span className="stage-option-content">
                <span className="stage-icon">{stage.icon}</span>
                <span className="stage-copy">
                  <strong>{stage.title}</strong>
                  <small>{stage.detail}</small>
                </span>
              </span>
            </Radio>
          ))}
        </Radio.Group>

        <div className="stage-feedback" aria-live="polite">
          {isUnsupported && (
            <Alert
              type="warning"
              showIcon
              title="当前仅支持小学与高中阶段学习"
              description="初中内容正在准备中，请先选择小学或高中阶段。"
            />
          )}
          {errorMessage && <Alert type="error" showIcon title={errorMessage} />}
        </div>

        <Button
          className="stage-submit"
          type="primary"
          size="large"
          block
          disabled={isUnsupported || selectedStage === null}
          loading={saving}
          onClick={handleContinue}
        >
          开始学习
        </Button>
      </div>
    </main>
  )
}
