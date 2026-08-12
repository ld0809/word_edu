import { FlagOutlined } from '@ant-design/icons'
import { Alert, Button, Modal, Radio, Space, message } from 'antd'
import { useEffect, useState } from 'react'
import { api, getSafeErrorMessage } from '../api/client'
import type { WordFeedbackIssueType } from '../api/types'

const ISSUE_OPTIONS: Array<{ value: WordFeedbackIssueType; label: string }> = [
  { value: 'image_mismatch', label: '图片表达与词义不符' },
  { value: 'definition_incomplete', label: '释义不全' },
  { value: 'forms_incomplete', label: '词形变化不全' },
  { value: 'example_error', label: '例句有错误' },
]

interface WordFeedbackButtonProps {
  wordId: string
  lemma: string
  sessionId?: string | null
}

export function WordFeedbackButton({
  wordId,
  lemma,
  sessionId,
}: WordFeedbackButtonProps) {
  const [open, setOpen] = useState(false)
  const [issueType, setIssueType] = useState<WordFeedbackIssueType | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    setOpen(false)
    setIssueType(null)
    setError('')
    setSubmitting(false)
  }, [wordId])

  async function submitFeedback() {
    if (!issueType || submitting) return
    setSubmitting(true)
    setError('')
    try {
      await api.createWordFeedback({
        wordId,
        issueType,
        sessionId: sessionId ?? null,
      })
      message.success('反馈已提交，感谢帮助改进。')
      setOpen(false)
      setIssueType(null)
    } catch (submitError) {
      setError(getSafeErrorMessage(submitError, '反馈提交失败，请稍后重试。'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <Button
        className="word-feedback-trigger"
        type="text"
        size="small"
        icon={<FlagOutlined />}
        onClick={() => setOpen(true)}
        aria-label={`反馈 ${lemma} 的内容问题`}
      >
        反馈问题
      </Button>

      <Modal
        title={`反馈：${lemma}`}
        open={open}
        onCancel={() => {
          if (submitting) return
          setOpen(false)
          setError('')
        }}
        onOk={submitFeedback}
        okText="提交反馈"
        cancelText="取消"
        confirmLoading={submitting}
        okButtonProps={{ disabled: !issueType }}
        destroyOnHidden
      >
        <p className="word-feedback-hint">请选择最接近的问题类型，便于后续集中优化。</p>
        <Radio.Group
          className="word-feedback-options"
          value={issueType ?? undefined}
          onChange={(event) => setIssueType(event.target.value)}
        >
          <Space orientation="vertical" size={10}>
            {ISSUE_OPTIONS.map((option) => (
              <Radio key={option.value} value={option.value}>
                {option.label}
              </Radio>
            ))}
          </Space>
        </Radio.Group>
        {error && (
          <Alert className="word-feedback-error" type="error" showIcon title={error} />
        )}
      </Modal>
    </>
  )
}
