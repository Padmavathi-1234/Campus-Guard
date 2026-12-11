import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError } from '../../api/client.js'
import { useAuth } from '../../auth/AuthContext.jsx'

const ROLE_HOME = {
  student: '/student',
  staff: '/staff',
  operator: '/operator',
}

export default function LoginPage() {
  const navigate = useNavigate()
  const { login } = useAuth()
  const emailInputRef = useRef(null)
  const passwordInputRef = useRef(null)

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    if (isSubmitting) return

    const trimmedEmail = email.trim()
    if (!trimmedEmail) {
      setError('Enter your email address.')
      emailInputRef.current?.focus()
      return
    }
    if (!password) {
      setError('Enter your password.')
      passwordInputRef.current?.focus()
      return
    }

    setError('')
    setIsSubmitting(true)
    try {
      const user = await login(trimmedEmail, password)
      navigate(ROLE_HOME[user.role] ?? '/login', { replace: true })
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError('Email or password is not correct.')
      } else {
        setError(err?.message || 'Sign in failed.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-void text-text">
      <header className="hero w-full px-6 py-8 sm:py-12">
        <div className="mx-auto max-w-[1100px]">
          <div className="flex items-center gap-3">
            <span
              aria-hidden="true"
              className="inline-block h-4 w-4 bg-on-shout"
            />
            <span className="text-xl font-extrabold tracking-tight text-on-shout">
              CAMPUSGUARD
            </span>
          </div>
          <p className="mt-4 max-w-2xl text-[clamp(32px,6vw,56px)] font-extrabold leading-[1.05] text-on-shout">
            Beyond Alerts. Towards Coordinated Safety.
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-md px-4 py-8 sm:py-12">
        <section className="glass shadow-lg" aria-labelledby="login-heading">
          <h1 id="login-heading" className="text-[28px] font-bold leading-[1.2] text-text">
            Sign in
          </h1>
          <p className="mt-2 text-sm text-text-muted">
            Sign in with your campus account to view or report in-app alerts.
          </p>

          <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-4">
            {error && (
              <div role="alert" className="feedback--error text-sm font-medium">
                {error}
              </div>
            )}

            <div>
              <label
                htmlFor="login-email"
                className="block text-sm font-medium text-text"
              >
                Email
              </label>
              <input
                ref={emailInputRef}
                id="login-email"
                name="email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                aria-invalid={Boolean(error) || undefined}
                className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
                required
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-sm font-medium text-text"
              >
                Password
              </label>
              <input
                ref={passwordInputRef}
                id="login-password"
                name="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                aria-invalid={Boolean(error) || undefined}
                className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
                required
              />
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              aria-busy={isSubmitting || undefined}
              className="btn btn--primary mt-2 w-full text-base"
            >
              {isSubmitting ? 'Sending…' : 'Sign in'}
            </button>
          </form>
        </section>

        <p className="mt-4 text-center text-sm text-text-muted">
          Local demo build. Alerts appear in this app.
        </p>
      </main>
    </div>
  )
}
