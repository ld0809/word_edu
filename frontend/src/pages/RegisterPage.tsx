import {
  LockOutlined,
  MailOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons'
import { Alert, Button, Form, Input, Typography } from 'antd'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, getSafeErrorMessage } from '../api/client'
import { useAuth } from '../auth/auth-context'
import { AuthLayout } from '../components/AuthLayout'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

interface RegisterValues {
  email: string
  code: string
  password: string
  confirmPassword: string
}

const passwordPattern = /^(?=.*[A-Za-z])(?=.*\d).{8,}$/

export function RegisterPage() {
  useDocumentTitle('注册 · 知词')
  const auth = useAuth()
  const navigate = useNavigate()
  const [form] = Form.useForm<RegisterValues>()
  const [errorMessage, setErrorMessage] = useState('')
  const [developmentCode, setDevelopmentCode] = useState('')
  const [countdown, setCountdown] = useState(0)
  const [sending, setSending] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (countdown <= 0) return
    const timer = window.setInterval(() => {
      setCountdown((current) => Math.max(0, current - 1))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [countdown])

  async function sendCode() {
    setErrorMessage('')
    try {
      const { email } = await form.validateFields(['email'])
      setSending(true)
      const response = await api.requestVerificationCode(email)
      setCountdown(response.resendAfterSeconds || 60)
      setDevelopmentCode(response.developmentCode ?? '')
    } catch (error) {
      if (error && typeof error === 'object' && 'errorFields' in error) return
      setErrorMessage(
        getSafeErrorMessage(error, '验证码发送失败，请稍后重试。'),
      )
    } finally {
      setSending(false)
    }
  }

  async function handleSubmit(values: RegisterValues) {
    setSubmitting(true)
    setErrorMessage('')
    try {
      const user = await auth.register(values.email, values.password, values.code)
      const stageReady =
        user.learningStage === 'high' || user.learningStage === 'elementary'
      navigate(stageReady ? '/learn' : '/onboarding/stage', { replace: true })
    } catch (error) {
      setErrorMessage(getSafeErrorMessage(error, '注册失败，请稍后重试。'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout>
      <header className="auth-heading">
        <Typography.Title level={1}>创建账号</Typography.Title>
        <Typography.Text type="secondary">使用邮箱开始学习</Typography.Text>
      </header>

      <div aria-live="polite">
        {errorMessage && (
          <Alert className="form-alert" type="error" showIcon title={errorMessage} />
        )}
        {developmentCode && (
          <Alert
            className="form-alert"
            type="info"
            showIcon
            title="开发环境验证码"
            description={<code>{developmentCode}</code>}
          />
        )}
      </div>

      <Form<RegisterValues>
        form={form}
        layout="vertical"
        requiredMark={false}
        onFinish={handleSubmit}
        autoComplete="on"
      >
        <Form.Item
          name="email"
          label="邮箱"
          rules={[
            { required: true, message: '请输入邮箱。' },
            { type: 'email', message: '请输入有效的邮箱地址。' },
          ]}
        >
          <Input
            size="large"
            prefix={<MailOutlined aria-hidden="true" />}
            placeholder="student@example.com"
            autoComplete="email"
          />
        </Form.Item>

        <Form.Item label="邮箱验证码" htmlFor="verification-code" required>
          <div className="verification-row">
            <Form.Item
              name="code"
              noStyle
              rules={[{ required: true, message: '请输入邮箱验证码。' }]}
            >
              <Input
                size="large"
                id="verification-code"
                prefix={<SafetyCertificateOutlined aria-hidden="true" />}
                placeholder="6 位验证码"
                aria-label="邮箱验证码"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
              />
            </Form.Item>
            <Button
              className="verification-button"
              size="large"
              onClick={sendCode}
              loading={sending}
              disabled={countdown > 0}
            >
              {countdown > 0 ? `${countdown} 秒后重发` : '发送验证码'}
            </Button>
          </div>
        </Form.Item>

        <Form.Item
          name="password"
          label="密码"
          extra="至少 8 位，且同时包含字母和数字"
          rules={[
            { required: true, message: '请输入密码。' },
            {
              pattern: passwordPattern,
              message: '密码至少 8 位，且需同时包含字母和数字。',
            },
          ]}
        >
          <Input.Password
            size="large"
            prefix={<LockOutlined aria-hidden="true" />}
            placeholder="设置密码"
            autoComplete="new-password"
          />
        </Form.Item>
        <Form.Item
          name="confirmPassword"
          label="确认密码"
          dependencies={['password']}
          rules={[
            { required: true, message: '请再次输入密码。' },
            ({ getFieldValue }) => ({
              validator(_, value) {
                return !value || getFieldValue('password') === value
                  ? Promise.resolve()
                  : Promise.reject(new Error('两次输入的密码不一致。'))
              },
            }),
          ]}
        >
          <Input.Password
            size="large"
            prefix={<LockOutlined aria-hidden="true" />}
            placeholder="再次输入密码"
            autoComplete="new-password"
          />
        </Form.Item>

        <Button
          className="primary-form-action"
          type="primary"
          htmlType="submit"
          size="large"
          loading={submitting}
          block
        >
          注册并继续
        </Button>
      </Form>

      <p className="auth-switch">
        已有账号？<Link to="/login">返回登录</Link>
      </p>
    </AuthLayout>
  )
}
