import { useState } from 'react'
import { useAuth } from '../../auth/AuthContext.jsx'
import ActiveAlerts from '../student/ActiveAlerts.jsx'
import MyReports from '../student/MyReports.jsx'
import ReportForm from '../student/ReportForm.jsx'

export default function StaffHome({ token: providedToken = null, user: providedUser = null }) {
  const auth = useAuth()
  const token = providedToken ?? auth.token
  const user = providedUser ?? auth.user
  const [refreshKey, setRefreshKey] = useState(0)

  return (
    <main className="mx-auto max-w-3xl space-y-6 p-6">
      <header>
        <h1 className="text-2xl font-bold">Staff</h1>
        <p className="text-text-muted">Submit a report or check the status of your submissions.</p>
      </header>

      {!token ? (
        <p className="card text-sm text-text-muted">
          Sign in first to submit a report or view your submissions.
        </p>
      ) : (
        <>
          <ActiveAlerts token={token} />
          <ReportForm
            token={token}
            user={user}
            onSubmitted={() => setRefreshKey((value) => value + 1)}
          />
          <MyReports token={token} refreshKey={refreshKey} />
        </>
      )}
    </main>
  )
}
