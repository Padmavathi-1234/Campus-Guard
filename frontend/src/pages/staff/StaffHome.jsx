import { useState } from 'react'
import { useAuth } from '../../auth/AuthContext.jsx'
import Layout from '../../components/Layout.jsx'
import RegisterAccount from '../../components/RegisterAccount.jsx'
import SafetyUpdatesPanel from '../../components/SafetyUpdatesPanel.jsx'
import ActiveAlerts from '../student/ActiveAlerts.jsx'
import MyReports from '../student/MyReports.jsx'
import ReportForm from '../student/ReportForm.jsx'

const NAV_ITEMS = [
  { id: 'alerts', label: 'Active alerts' },
  { id: 'safety', label: 'Safety updates' },
  { id: 'report', label: 'Submit report' },
  { id: 'reports', label: 'My reports' },
  { id: 'register', label: 'Register student' },
]

export default function StaffHome({ token: providedToken = null, user: providedUser = null }) {
  const auth = useAuth()
  const token = providedToken ?? auth.token
  const user = providedUser ?? auth.user
  const [activeTab, setActiveTab] = useState('alerts')
  const [refreshKey, setRefreshKey] = useState(0)

  return (
    <Layout
      roleLabel="Staff"
      navItems={token ? NAV_ITEMS : []}
      activeTab={activeTab}
      onTabChange={setActiveTab}
    >
      <header>
        <h1 className="text-2xl font-bold">Staff</h1>
        <p className="text-text-muted">
          View active in-app alerts, submit a report, check your submissions, or register a student.
        </p>
      </header>

      {!token ? (
        <p className="card text-sm text-text-muted">
          Sign in first to view active alerts, submit a report, or view your submissions.
        </p>
      ) : (
        <>
          {activeTab === 'alerts' && <ActiveAlerts token={token} />}
          {activeTab === 'safety' && <SafetyUpdatesPanel token={token} />}
          {activeTab === 'report' && (
            <ReportForm
              token={token}
              user={user}
              onSubmitted={() => {
                setRefreshKey((value) => value + 1)
                setActiveTab('reports')
              }}
            />
          )}
          {activeTab === 'reports' && <MyReports token={token} refreshKey={refreshKey} />}
          {activeTab === 'register' && <RegisterAccount token={token} user={user} />}
        </>
      )}
    </Layout>
  )
}
