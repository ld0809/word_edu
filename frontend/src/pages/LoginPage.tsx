import { LockOutlined, MailOutlined } from '@ant-design/icons'
import { Alert, Button, Form, Input, Typography } from 'antd'
import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { getSafeErrorMessage } from '../api/client'
import { useAuth } from '../auth/auth-context'
import { AuthLayout } from '../components/AuthLayout'
import { useDocumentTitle } from '../hooks/useDocumentTitle'

interface LoginValues {
  email: string
  password: string
}

export function LoginPage() {
  useDocumentTitle('登录 · 知词')
  const auth = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [errorMessage, setErrorMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(values: LoginValues) {
    setSubmitting(true)
    setErrorMessage('')
    try {
      const user = await auth.login(values.email, values.password)
      const requestedPath = (location.state as { from?: string } | null)?.from
      const stageReady =
        user.learningStage === 'high' || user.learningStage === 'elementary'
      navigate(
        stageReady
          ? requestedPath === '/learn'
            ? requestedPath
            : '/learn'
          : '/onboarding/stage',
        { replace: true },
      )
    } catch (error) {
      setErrorMessage(getSafeErrorMessage(error, '登录失败，请稍后重试。'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout>
      <header className="auth-heading">
        <Typography.Title level={1}>登录</Typography.Title>
        <Typography.Text type="secondary">继续今天的英语学习</Typography.Text>
      </header>

      {errorMessage && (
        <Alert className="form-alert" type="error" showIcon title={errorMessage} />
      )}

      <Form<LoginValues>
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
        <Form.Item
          name="password"
          label="密码"
          rules={[{ required: true, message: '请输入密码。' }]}
        >
          <Input.Password
            size="large"
            prefix={<LockOutlined aria-hidden="true" />}
            placeholder="请输入密码"
            autoComplete="current-password"
          />
        </Form.Item>
        <Button
          className="primary-form-action"
          type="primary"
          htmlType="submit"
          size="large"
          loading={submitting}
          aria-label="登录"
          block
        >
          登录
        </Button>
      </Form>

      <p className="auth-switch">
        还没有账号？<Link to="/register">注册账号</Link>
      </p>
    </AuthLayout>
  )
}
