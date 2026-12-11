import { useCallback, useEffect, useState } from 'react'
import { getZones } from '../../api/client.js'
import {
  getOperatorAlerts,
  postAlertUpdate,
  updateAlertStatus,
} from '../../api/endpoints.js'
import SeverityBadge from '../../components/SeverityBadge.jsx'
import ZoneFilter from '../../components/ZoneFilter.jsx'
import ResponseView from './ResponseView.jsx'

const UPDATE_MAX_LENGTH = 500

function formatTime(isoString) {
  if (!isoString) return ''
  const parsed = new Date(isoString)
  if (Number.isNaN(parsed.getTime())) return isoString
  return parsed.toLocaleString()
}

function formatScope(alert) {
  if (alert.zone_id == null) return 'Campus-wide'
  return alert.zone_name ?? `Zone #${alert.zone_id}`
}

export default function ActiveAlertsOps({
  token,
  user = null,
  alerts: providedAlerts = null,
}) {
  const isForbiddenRole = Boolean(user?.role && user.role !== 'operator')
  const [alerts, setAlerts] = useState(providedAlerts ?? [])
  const [zones, setZones] = useState([])
  const [zoneId, setZoneId] = useState(null)
  const [loading, setLoading] = useState(
    !isForbiddenRole && providedAlerts === null && Boolean(token),
  )
  const [loadError, setLoadError] = useState('')
  const [drafts, setDrafts] = useState({})
  const [actionStates, setActionStates] = useState({})
  const [openResponses, setOpenResponses] = useState({})
  const [responseRefreshKeys, setResponseRefreshKeys] = useState({})

  useEffect(() => {
    if (isForbiddenRole || !token || providedAlerts !== null) return
    let cancelled = false
    getZones(token)
      .then((list) => {
        if (!cancelled) setZones(Array.isArray(list) ? list : [])
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [isForbiddenRole, providedAlerts, token])

  const loadAlerts = useCallback(() => {
    if (isForbiddenRole || !token || providedAlerts !== null) return
    setLoading(true)
    setLoadError('')
    getOperatorAlerts(token, null, zoneId)
      .then((list) => setAlerts(Array.isArray(list) ? list : []))
      .catch((err) => setLoadError(err?.message || 'Could not load alerts.'))
      .finally(() => setLoading(false))
  }, [isForbiddenRole, providedAlerts, token, zoneId])

  useEffect(() => {
    if (isForbiddenRole) return
    if (providedAlerts !== null) {
      setAlerts(providedAlerts)
      setLoading(false)
      return
    }
    loadAlerts()
  }, [isForbiddenRole, providedAlerts, loadAlerts])

  if (isForbiddenRole) {
    return (
      <div role="alert" className="feedback--error text-sm font-medium">
        Only operators can manage alerts.
      </div>
    )
  }

  async function handlePostUpdate(event, alertId) {
    event.preventDefault()
    const message = (drafts[alertId] ?? '').trim()
    if (!message) {
      setActionStates((prev) => ({
        ...prev,
        [alertId]: { busy: false, statusMessage: '', error: 'Enter an update message.' },
      }))
      return
    }

    setActionStates((prev) => ({
      ...prev,
      [alertId]: { busy: true, statusMessage: '', error: '' },
    }))
    try {
      await postAlertUpdate(alertId, message, token)
      setDrafts((prev) => ({ ...prev, [alertId]: '' }))
      setActionStates((prev) => ({
        ...prev,
        [alertId]: { busy: false, statusMessage: 'Update posted.', error: '' },
      }))
      setResponseRefreshKeys((prev) => ({
        ...prev,
        [alertId]: (prev[alertId] ?? 0) + 1,
      }))
    } catch (err) {
      setActionStates((prev) => ({
        ...prev,
        [alertId]: {
          busy: false,
          statusMessage: '',
          error: err?.message || 'Could not post update.',
        },
      }))
    }
  }

  async function handleStatusChange(alert) {
    const nextStatus = alert.status === 'resolved' ? 'active' : 'resolved'
    setActionStates((prev) => ({
      ...prev,
      [alert.id]: { busy: true, statusMessage: '', error: '' },
    }))
    try {
      const updated = await updateAlertStatus(alert.id, nextStatus, token)
      setAlerts((prev) =>
        prev.map((item) => (item.id === alert.id ? { ...item, ...updated } : item)),
      )
      setActionStates((prev) => ({
        ...prev,
        [alert.id]: {
          busy: false,
          statusMessage:
            nextStatus === 'resolved' ? 'Alert marked resolved.' : 'Alert reactivated.',
          error: '',
        },
      }))
    } catch (err) {
      setActionStates((prev) => ({
        ...prev,
        [alert.id]: {
          busy: false,
          statusMessage: '',
          error: err?.message || 'Could not update alert status.',
        },
      }))
    }
  }

  return (
    <section className="card space-y-4" aria-labelledby="operator-alerts-heading">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="operator-alerts-heading" className="text-[22px] font-bold leading-[1.25] text-text">
          Operator alerts
        </h2>
        <div className="flex flex-wrap items-center gap-2">
          {token && providedAlerts === null && (
            <ZoneFilter
              isOperator
              zones={zones}
              value={zoneId}
              onChange={setZoneId}
              id="operator-alerts-zone-filter"
            />
          )}
          {token && providedAlerts === null && (
            <button type="button" onClick={loadAlerts} className="btn btn--secondary text-xs">
              Refresh
            </button>
          )}
        </div>
      </div>

      {loading && (
        <p role="status" className="text-sm text-text-muted">
          Loading…
        </p>
      )}

      {loadError && (
        <div
          role="alert"
          className="feedback--error flex items-center justify-between gap-3 text-sm"
        >
          <span>{loadError}</span>
          <button type="button" onClick={loadAlerts} className="btn btn--secondary text-xs">
            Try again
          </button>
        </div>
      )}

      {!loading && !loadError && alerts.length === 0 && (
        <div className="rounded-lg border border-dashed border-line p-6 text-center">
          <p className="text-base text-text">No alerts have been created yet.</p>
          <p className="mt-1 text-sm text-text-muted">
            Approve a pending report before creating an in-app alert.
          </p>
        </div>
      )}

      {!loading && !loadError && alerts.length > 0 && (
        <ul className="space-y-4">
          {alerts.map((alert) => {
            const draft = drafts[alert.id] ?? ''
            const draftLen = draft.length
            const counterColor =
              draftLen >= UPDATE_MAX_LENGTH
                ? 'text-[#FCA5A5]'
                : draftLen >= Math.floor(UPDATE_MAX_LENGTH * 0.9)
                  ? 'text-[#FDBA74]'
                  : 'text-text-muted'
            const state = actionStates[alert.id] ?? {}
            const isResolved = alert.status === 'resolved'
            const responsesOpen = Boolean(openResponses[alert.id])

            return (
              <li
                key={alert.id}
                className="space-y-4 rounded-[8px] border border-line bg-surface-raised p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <SeverityBadge severity={alert.severity} />
                    <h3 className="text-lg font-semibold capitalize text-text">
                      {alert.type}
                    </h3>
                    <span className="rounded-full border border-line px-2.5 py-0.5 text-xs font-semibold uppercase text-text-muted">
                      {isResolved ? 'RESOLVED' : 'ACTIVE'}
                    </span>
                  </div>
                  <span className="text-sm text-text-muted">{formatScope(alert)}</span>
                </div>

                <p className="max-w-[70ch] text-base text-text">{alert.instructions}</p>
                <p className="text-xs text-text-muted">
                  Issued {formatTime(alert.created_at)}
                </p>

                {state.statusMessage && (
                  <div role="status" className="feedback--success text-sm font-medium">
                    {state.statusMessage}
                  </div>
                )}

                {state.error && (
                  <div role="alert" className="feedback--error text-sm font-medium">
                    {state.error}
                  </div>
                )}

                <form
                  onSubmit={(event) => handlePostUpdate(event, alert.id)}
                  noValidate
                  className="space-y-2"
                >
                  <label
                    htmlFor={`alert-update-${alert.id}`}
                    className="block text-sm font-medium text-text"
                  >
                    Alert update
                  </label>
                  <textarea
                    id={`alert-update-${alert.id}`}
                    rows={3}
                    maxLength={UPDATE_MAX_LENGTH}
                    value={draft}
                    disabled={state.busy}
                    onChange={(event) =>
                      setDrafts((prev) => ({
                        ...prev,
                        [alert.id]: event.target.value.slice(0, UPDATE_MAX_LENGTH),
                      }))
                    }
                    aria-describedby={`alert-update-counter-${alert.id}`}
                    className="block min-h-[96px] w-full rounded-[6px] border border-line bg-surface p-3 text-base text-text"
                  />
                  <p
                    id={`alert-update-counter-${alert.id}`}
                    aria-label={`${draftLen} of ${UPDATE_MAX_LENGTH} characters used`}
                    className={`text-sm ${counterColor}`}
                  >
                    {draftLen} / {UPDATE_MAX_LENGTH} characters
                  </p>

                  <div className="flex flex-wrap gap-3 pt-1">
                    <button
                      type="submit"
                      disabled={state.busy}
                      className="btn btn--secondary text-sm"
                    >
                      {state.busy ? 'Saving…' : 'Post update'}
                    </button>

                    <button
                      type="button"
                      disabled={state.busy}
                      onClick={() => handleStatusChange(alert)}
                      className={
                        isResolved
                          ? 'btn btn--secondary text-sm'
                          : 'btn btn--destructive text-sm'
                      }
                    >
                      {isResolved ? 'Reactivate alert' : 'Mark resolved'}
                    </button>

                    <button
                      type="button"
                      onClick={() =>
                        setOpenResponses((prev) => ({
                          ...prev,
                          [alert.id]: !prev[alert.id],
                        }))
                      }
                      className="btn btn--secondary text-sm"
                    >
                      {responsesOpen ? 'Hide responses' : 'View responses'}
                    </button>
                  </div>
                </form>

                {responsesOpen && (
                  <ResponseView
                    alertId={alert.id}
                    token={token}
                    user={user}
                    refreshKey={responseRefreshKeys[alert.id] ?? 0}
                  />
                )}
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
