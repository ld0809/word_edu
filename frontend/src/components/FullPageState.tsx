import { Button, Result, Spin } from 'antd'
import { AppLogo } from './AppLogo'

export function SessionLoading() {
  return (
    <main className="full-page-state">
      <AppLogo link={false} />
      <div className="loading-status" role="status" aria-live="polite">
        <Spin size="large" />
        <span>正在恢复登录状态</span>
      </div>
    </main>
  )
}

export function SessionRestoreError({ onRetry }: { onRetry: () => void }) {
  return (
    <main className="full-page-state">
      <Result
        status="warning"
        title="暂时无法确认登录状态"
        subTitle="请检查网络连接后重试。"
        extra={
          <Button type="primary" onClick={onRetry}>
            重试
          </Button>
        }
      />
    </main>
  )
}

