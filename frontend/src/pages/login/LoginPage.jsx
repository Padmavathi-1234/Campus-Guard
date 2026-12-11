import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError, getPublicZones } from '../../api/client.js'
import { useAuth } from '../../auth/AuthContext.jsx'

const ROLE_HOME = {
  student: '/student',
  staff: '/staff',
  operator: '/operator',
}

export default function LoginPage() {
  const navigate = useNavigate()
  const { login, register } = useAuth()
  const emailInputRef = useRef(null)
  const passwordInputRef = useRef(null)
  const nameInputRef = useRef(null)

  const [mode, setMode] = useState('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [zones, setZones] = useState([])
  const [zoneId, setZoneId] = useState('')
  const [loadingZones, setLoadingZones] = useState(false)
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    if (mode !== 'register' || zones.length > 0) return
    let cancelled = false
    setLoadingZones(true)
    getPublicZones()
      .then((list) => {
        if (cancelled) return
        const items = Array.isArray(list) ? list : []
        setZones(items)
        if (items.length > 0) {
          setZoneId((prev) => prev || String(items[0].id))
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err?.message || 'Could not load campus zones.')
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingZones(false)
      })
    return () => {
      cancelled = true
    }
  }, [mode, zones.length])

  function switchMode(nextMode) {
    setMode(nextMode)
    setError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (isSubmitting) return

    const trimmedEmail = email.trim()
    if (mode === 'register') {
      const trimmedName = name.trim()
      if (!trimmedName) {
        setError('Enter your full name.')
        nameInputRef.current?.focus()
        return
      }
      if (!trimmedEmail) {
        setError('Enter your email address.')
        emailInputRef.current?.focus()
        return
      }
      if (!password || password.length < 8) {
        setError('Enter a password with at least 8 characters.')
        passwordInputRef.current?.focus()
        return
      }
      if (!zoneId) {
        setError('Select your campus zone.')
        return
      }

      setError('')
      setIsSubmitting(true)
      try {
        const user = await register({
          name: trimmedName,
          email: trimmedEmail,
          password,
          zone_id: Number(zoneId),
        })
        navigate(ROLE_HOME[user.role] ?? '/student', { replace: true })
      } catch (err) {
        setError(err?.message || 'Registration failed.')
      } finally {
        setIsSubmitting(false)
      }
      return
    }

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

  const isRegister = mode === 'register'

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
            {isRegister ? 'Register' : 'Sign in'}
          </h1>
          <p className="mt-2 text-sm text-text-muted">
            {isRegister
              ? 'Create an account to view and report in-app alerts. New accounts sign in as Student by default.'
              : 'Sign in with your campus account to view or report in-app alerts.'}
          </p>

          <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-4">
            {error && (
              <div role="alert" className="feedback--error text-sm font-medium">
                {error}
              </div>
            )}

            {isRegister && (
              <div>
                <label
                  htmlFor="register-name"
                  className="block text-sm font-medium text-text"
                >
                  Full name
                </label>
                <input
                  ref={nameInputRef}
                  id="register-name"
                  name="name"
                  type="text"
                  autoComplete="name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
                  required
                />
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
                {isRegister ? 'Password (minimum 8 characters)' : 'Password'}
              </label>
              <input
                ref={passwordInputRef}
                id="login-password"
                name="password"
                type="password"
                autoComplete={isRegister ? 'new-password' : 'current-password'}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                aria-invalid={Boolean(error) || undefined}
                className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
                required
              />
            </div>

            {isRegister && (
              <div>
                <label
                  htmlFor="register-zone"
                  className="block text-sm font-medium text-text"
                >
                  Zone
                </label>
                <select
                  id="register-zone"
                  name="zone_id"
                  value={zoneId}
                  disabled={loadingZones}
                  onChange={(event) => setZoneId(event.target.value)}
                  className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
                  required
                >
                  <option value="">
                    {loadingZones ? 'Loading zones…' : 'Select a zone'}
                  </option>
                  {zones.map((zone) => (
                    <option key={zone.id} value={String(zone.id)}>
                      {zone.name}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <button
              type="submit"
              disabled={isSubmitting || (isRegister && loadingZones)}
              aria-busy={isSubmitting || undefined}
              className="btn btn--primary mt-2 w-full text-base"
            >
              {isSubmitting
                ? 'Sending…'
                : isRegister
                  ? 'Create student account'
                  : 'Sign in'}
            </button>
          </form>

          <div className="mt-4 border-t border-line pt-4 text-center">
            {isRegister ? (
              <button
                type="button"
                onClick={() => switchMode('login')}
                className="btn btn--secondary w-full text-sm"
              >
                Back to sign in
              </button>
            ) : (
              <button
                type="button"
                onClick={() => switchMode('register')}
                className="btn btn--secondary w-full text-sm"
              >
                Register
              </button>
            )}
          </div>
        </section>

        <p className="mt-4 text-center text-sm text-text-muted">
          Local demo build. Alerts appear in this app.
        </p>
      </main>
    </div>
  )
}
