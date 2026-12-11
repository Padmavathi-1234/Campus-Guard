import { useState } from 'react'
import { useAuth } from '../../auth/AuthContext.jsx'
import Layout from '../../components/Layout.jsx'
import RegisterAccount from '../../components/RegisterAccount.jsx'
import SafetyUpdatesPanel from '../../components/SafetyUpdatesPanel.jsx'
import ActiveAlertsOps from './ActiveAlertsOps.jsx'
import AlertComposer from './AlertComposer.jsx'
import AuditView from './AuditView.jsx'
import DeadLetters from './DeadLetters.jsx'
import DecisionPanel from './DecisionPanel.jsx'
import Queue from './Queue.jsx'

const NAV_ITEMS = [
  { id: 'queue', label: 'Verification queue' },
  { id: 'alerts', label: 'Active alerts' },
  { id: 'safety', label: 'Safety updates' },
  { id: 'audit', label: 'Audit log' },
  { id: 'dead-letters', label: 'Dead letters' },
  { id: 'register', label: 'Register account' },
]

export default function OperatorHome({ token: providedToken = null, user: providedUser = null }) {
  const auth = useAuth()
  const token = providedToken ?? auth.token
  const user = providedUser ?? auth.user
  const [activeTab, setActiveTab] = useState('queue')
  const [selectedIncident, setSelectedIncident] = useState(null)
  const [queueItems, setQueueItems] = useState([])
  const [queueRefreshKey, setQueueRefreshKey] = useState(0)

  function handleDecided(updatedIncident) {
    setSelectedIncident(updatedIncident)
    setQueueRefreshKey((value) => value + 1)
  }

  return (
    <Layout
      roleLabel="Operator"
      navItems={token ? NAV_ITEMS : []}
      activeTab={activeTab}
      onTabChange={setActiveTab}
    >
      <header>
        <h1 className="text-2xl font-bold">Operator</h1>
        <p className="text-text-muted">Review pending reports before creating any in-app alert.</p>
      </header>

      {!token ? (
        <p className="card text-sm text-text-muted">
          Sign in as an operator to view the verification queue.
        </p>
      ) : (
        <>
          {activeTab === 'queue' && (
            <div className="grid gap-6 lg:grid-cols-[2fr_3fr]">
              <Queue
                token={token}
                refreshKey={queueRefreshKey}
                selectedId={selectedIncident?.id ?? null}
                onSelect={setSelectedIncident}
                onItemsLoaded={setQueueItems}
              />
              <div className="space-y-6">
                {selectedIncident ? (
                  <>
                    <DecisionPanel
                      incident={selectedIncident}
                      token={token}
                      onDecided={handleDecided}
                      duplicateCandidates={queueItems}
                    />
                    {selectedIncident.status === 'approved' && (
                      <div role="status" className="feedback--info text-sm">
                        Report approved. Set severity, instructions, and scope below, then click Create in-app alert to notify students and staff.
                      </div>
                    )}
                    <AlertComposer
                      incident={selectedIncident}
                      token={token}
                      onAlertCreated={() => setActiveTab('alerts')}
                    />
                  </>
                ) : (
                  <section className="card">
                    <p className="text-sm text-text-muted">
                      Select a report from the verification queue to approve, reject, or compose an in-app alert.
                    </p>
                  </section>
                )}
              </div>
            </div>
          )}

          {activeTab === 'alerts' && <ActiveAlertsOps token={token} user={user} />}

          {activeTab === 'safety' && <SafetyUpdatesPanel token={token} canPublish />}

          {activeTab === 'audit' && <AuditView token={token} />}

          {activeTab === 'dead-letters' && <DeadLetters token={token} />}

          {activeTab === 'register' && <RegisterAccount token={token} user={user} />}
        </>
      )}
    </Layout>
  )
}
