import { useAuth } from '../../auth/AuthContext.jsx'
import Queue from './Queue.jsx'

export default function OperatorHome({ token: providedToken = null }) {
  const auth = useAuth()
  const token = providedToken ?? auth.token

  return (
    <main className="mx-auto max-w-4xl space-y-6 p-6">
      <header>
        <h1 className="text-2xl font-bold">Operator</h1>
        <p className="text-text-muted">Review pending reports before creating any in-app alert.</p>
      </header>

      {!token ? (
        <p className="card text-sm text-text-muted">
          Sign in as an operator to view the verification queue.
        </p>
      ) : (
        <Queue token={token} />
      )}
    </main>
  )
}
