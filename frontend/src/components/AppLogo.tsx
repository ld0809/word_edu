import { ReadOutlined } from '@ant-design/icons'
import { Link } from 'react-router-dom'

export function AppLogo({ link = true }: { link?: boolean }) {
  const content = (
    <>
      <span className="app-logo-mark" aria-hidden="true">
        <ReadOutlined />
      </span>
      <span className="app-logo-copy">
        <strong>知词</strong>
        <small>高中英语学习</small>
      </span>
    </>
  )

  return link ? (
    <Link className="app-logo" to="/" aria-label="知词首页">
      {content}
    </Link>
  ) : (
    <div className="app-logo">{content}</div>
  )
}

