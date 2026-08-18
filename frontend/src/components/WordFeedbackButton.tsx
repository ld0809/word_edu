import { FlagOutlined } from '@ant-design/icons'
import { Alert, Button, Checkbox, Input, Modal, Space, message } from 'antd'
import { useMemo, useState } from 'react'
import { api, getSafeErrorMessage } from '../api/client'
import type { WordFeedbackIssueType } from '../api/types'

const ISSUE_OPTIONS: Array<{ value: WordFeedbackIssueType; label: string; placeholder: string }> = [
  {
    value: 'image_mismatch',
    label: '图片表达与词义不符',
    placeholder: '例如：图更像越野跑，而不是城市马拉松',
  },
  {
    value: 'definition_incomplete',
    label: '释义不全',
    placeholder: '例如：缺少动词义项，或中文释义不准确',
  },
  {
    value: 'forms_incomplete',
    label: '词形变化不全',
    placeholder: '例如：缺少过去分词，或某个词形错误',
  },
  {
    value: 'example_error',
    label: '例句有错误',
    placeholder: '例如：例句翻译不自然，或与词义不匹配',
  },
]

const EMPTY_NOTES: Record<WordFeedbackIssueType, string> = {
  image_mismatch: '',
  definition_incomplete: '',
  forms_incomplete: '',
  example_error: '',
}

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
  const [selectedTypes, setSelectedTypes] = useState<WordFeedbackIssueType[]>([])
  const [notes, setNotes] = useState(EMPTY_NOTES)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const [previousWordId, setPreviousWordId] = useState(wordId)
  if (previousWordId !== wordId) {
    setPreviousWordId(wordId)
    setOpen(false)
    setSelectedTypes([])
    setNotes(EMPTY_NOTES)
    setError('')
    setSubmitting(false)
  }

  const canSubmit = useMemo(() => selectedTypes.length > 0 && !submitting, [selectedTypes, submitting])

  function toggleType(issueType: WordFeedbackIssueType, checked: boolean) {
    setSelectedTypes((current) => {
      if (checked) {
        return current.includes(issueType) ? current : [...current, issueType]
      }
      return current.filter((value) => value !== issueType)
    })
    if (!checked) {
      setNotes((current) => ({ ...current, [issueType]: '' }))
    }
  }

  async function submitFeedback() {
    if (!canSubmit) return
    setSubmitting(true)
    setError('')
    try {
      await api.createWordFeedback({
        wordId,
        sessionId: sessionId ?? null,
        items: selectedTypes.map((issueType) => ({
          issueType,
          note: notes[issueType].trim() || null,
        })),
      })
      message.success(
        selectedTypes.length > 1
          ? `已提交 ${selectedTypes.length} 条反馈，感谢帮助改进。`
          : '反馈已提交，感谢帮助改进。',
      )
      setOpen(false)
      setSelectedTypes([])
      setNotes(EMPTY_NOTES)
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
        okButtonProps={{ disabled: !canSubmit }}
        destroyOnHidden
        width={560}
      >
        <p className="word-feedback-hint">
          可多选问题类型；每项后可补充说明，便于后续集中优化。
        </p>
        <Space className="word-feedback-options" orientation="vertical" size={14}>
          {ISSUE_OPTIONS.map((option) => {
            const checked = selectedTypes.includes(option.value)
            return (
              <div key={option.value} className="word-feedback-item">
                <Checkbox
                  checked={checked}
                  onChange={(event) => toggleType(option.value, event.target.checked)}
                >
                  {option.label}
                </Checkbox>
                {checked && (
                  <Input.TextArea
                    className="word-feedback-note"
                    value={notes[option.value]}
                    maxLength={500}
                    showCount
                    autoSize={{ minRows: 2, maxRows: 4 }}
                    placeholder={option.placeholder}
                    onChange={(event) =>
                      setNotes((current) => ({
                        ...current,
                        [option.value]: event.target.value,
                      }))
                    }
                    aria-label={`${option.label} 的改进说明`}
                  />
                )}
              </div>
            )
          })}
        </Space>
        {error && (
          <Alert className="word-feedback-error" type="error" showIcon title={error} />
        )}
      </Modal>
    </>
  )
}
