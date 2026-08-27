import { App as AntdApp, ConfigProvider } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import type { ReactNode } from 'react'
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import { useAuth } from './auth/auth-context'
import { SessionLoading, SessionRestoreError } from './components/FullPageState'
import { AdminStatsPage } from './pages/AdminStatsPage'
import { BookOnboardingPage } from './pages/BookOnboardingPage'
import { LandingPage } from './pages/LandingPage'
import { LearningPage } from './pages/LearningPage'
import { LearnHomePage } from './pages/LearnHomePage'
import { LoginPage } from './pages/LoginPage'
import { RegisterPage } from './pages/RegisterPage'
import { StageSelectionPage } from './pages/StageSelectionPage'
import { WordDetailPage } from './pages/WordDetailPage'
import { WordsIndexPage } from './pages/WordsIndexPage'

const SUPPORTED_STAGES = ['elementary', 'middle', 'high']

function isSupportedStage(stage: string | null | undefined): stage is 'elementary' | 'middle' | 'high' {
  return stage !== null && stage !== undefined && SUPPORTED_STAGES.includes(stage)
}

function destinationFor(stage: string | null | undefined) {
  return isSupportedStage(stage) ? '/learn' : '/onboarding/stage'
}

function PublicOnly({ children }: { children: ReactNode }) {
  const { status, user } = useAuth()
  if (status === 'authenticated') {
    return <Navigate to={destinationFor(user?.learningStage)} replace />
  }
  return children
}

function ProtectedRoute({
  children,
  needsLearningStage = false,
}: {
  children: ReactNode
  needsLearningStage?: boolean
}) {
  const { status, user } = useAuth()
  const location = useLocation()

  if (status === 'unauthenticated') {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location.pathname }}
      />
    )
  }
  if (needsLearningStage && !isSupportedStage(user?.learningStage)) {
    return <Navigate to="/onboarding/stage" replace />
  }
  return children
}

function HomeRedirect() {
  const { status, user } = useAuth()
  return (
    <Navigate
      to={
        status === 'authenticated'
          ? destinationFor(user?.learningStage)
          : '/'
      }
      replace
    />
  )
}

function AppRoutes() {
  const { status, refresh } = useAuth()

  if (status === 'loading') return <SessionLoading />
  if (status === 'error') return <SessionRestoreError onRetry={refresh} />

  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/words" element={<WordsIndexPage />} />
      <Route path="/words/:wordId" element={<WordDetailPage />} />
      <Route path="/admin/stats" element={<AdminStatsPage />} />
      <Route
        path="/login"
        element={
          <PublicOnly>
            <LoginPage />
          </PublicOnly>
        }
      />
      <Route
        path="/register"
        element={
          <PublicOnly>
            <RegisterPage />
          </PublicOnly>
        }
      />
      <Route
        path="/onboarding/stage"
        element={
          <ProtectedRoute>
            <StageSelectionPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/onboarding/book"
        element={
          <ProtectedRoute needsLearningStage>
            <BookOnboardingPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/learn"
        element={
          <ProtectedRoute needsLearningStage>
            <LearnHomePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/learn/session"
        element={
          <ProtectedRoute needsLearningStage>
            <LearningPage />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  )
}

function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          colorPrimary: '#237a57',
          colorInfo: '#237a57',
          colorText: '#1f2924',
          colorTextSecondary: '#5d6962',
          colorBgLayout: '#f3f5f4',
          borderRadius: 6,
          controlHeightLG: 48,
          fontFamily:
            'Inter, ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif',
        },
      }}
    >
      <AntdApp>
        <BrowserRouter>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </BrowserRouter>
      </AntdApp>
    </ConfigProvider>
  )
}

export default App
