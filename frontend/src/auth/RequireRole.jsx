import { Link, Navigate } from 'react-router-dom'
import { useAuth } from './AuthContext.jsx'

const ROLE_HOME = {
  student: '/student',
  staff: '/staff',
  operator: '/operator',
}

/**
 * Role-based route guard (cosmetic in UI; backend API remains authoritative per G3).
 */
export default function RequireRole({
  allowedRoles,
  user: providedUser = undefined,
  redirectUnauthenticated = false,
  children,
}) {
  const auth = useAuth()
  const user = providedUser !== undefined ? providedUser : auth.user

  if (!user) {
    if (redirectUnauthenticated) {
      return <Navigate to="/login" replace />
    }
    return children
  }

  const role = String(user.role || '').toLowerCase()
  const allowed = allowedRoles.map((item) => String(item).toLowerCase())

  if (!allowed.includes(role)) {
    const homePath = ROLE_HOME[role] ?? '/login'
    return (
      <main className="mx-auto max-w-2xl p-6">
        <section className="card space-y-4" role="alert">
          <h1 className="text-2xl font-bold text-text">Access restricted</h1>
          <p className="text-base text-text-muted">
            Your account does not have permission to view this screen.
          </p>
          <Link to={homePath} className="btn btn--secondary inline-flex">
            Go to your home screen
          </Link>
        </section>
      </main>
    )
  }

  return children
}
