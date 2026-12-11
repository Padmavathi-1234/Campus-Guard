import { useCallback, useEffect, useRef, useState } from 'react'
import { acknowledgeAlert, getActiveAlerts, requestAssistance } from '../../api/endpoints.js'
import SeverityBadge from '../../components/SeverityBadge.jsx'

const ASSIST_NOTE_MAX = 300

const SEVERITY_RANK = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
}

const LEFT_BORDER_COLOR = {
  low: '#7DD3FC',
  medium: '#FDBA74',
  high: '#FCA5A5',
}

function sortAlerts(list) {
  return [...list].sort((a, b) => {
    const rankA = SEVERITY_RANK[String(a.severity || '').toLowerCase()] ?? 99
    const rankB = SEVERITY_RANK[String(b.severity || '').toLowerCase()] ?? 99
    if (rankA !== rankB) return rankA - rankB
    const timeA = a.created_at ? new Date(a.created_at).getTime() : 0
    const timeB = b.created_at ? new Date(b.created_at).getTime() : 0
    if (timeA !== timeB) return timeB - timeA
    return (b.id ?? 0) - (a.id ?? 0)
  })
}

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

export default function ActiveAlerts({ token, alerts: providedAlerts = null }) {
  const [alerts, setAlerts] = useState(() =>
    providedAlerts !== null ? sortAlerts(providedAlerts) : [],
  )
  const [loading, setLoading] = useState(providedAlerts === null && Boolean(token))
  const [loadError, setLoadError] = useState('')
  const [newAlertNotice, setNewAlertNotice] = useState('')
  const [ackStates, setAckStates] = useState({})
  const [assistOpen, setAssistOpen] = useState({})
  const [assistNotes, setAssistNotes] = useState({})
  const [assistStates, setAssistStates] = useState({})
  const inFlightRef = useRef(new Set())
  const seenIdsRef = useRef(null)

  const loadAlerts = useCallback(
    ({ silent = false } = {}) => {
      if (!token || providedAlerts !== null) return
      if (!silent) setLoading(true)
      setLoadError('')
      getActiveAlerts(token)
        .then((list) => {
          const next = Array.isArray(list) ? sortAlerts(list) : []
          const nextIds = new Set(next.map((item) => item.id))
          if (seenIdsRef.current !== null) {
            const hasNew = next.some((item) => !seenIdsRef.current.has(item.id))
            if (hasNew) {
              setNewAlertNotice('New in-app alert received.')
            }
          }
          seenIdsRef.current = nextIds
          setAlerts(next)
        })
        .catch((err) => {
          if (!silent) {
            setLoadError(err?.message || 'Could not load active alerts.')
          }
        })
        .finally(() => {
          if (!silent) setLoading(false)
        })
    },
    [providedAlerts, token],
  )

  useEffect(() => {
    if (providedAlerts !== null) {
      setAlerts(sortAlerts(providedAlerts))
      setLoading(false)
      return
    }
    loadAlerts({ silent: false })
    if (!token) return undefined

    const intervalId = window.setInterval(() => {
      loadAlerts({ silent: true })
    }, 4000)

    const handleFocus = () => {
      loadAlerts({ silent: true })
    }
    window.addEventListener('focus', handleFocus)

    return () => {
      window.clearInterval(intervalId)
      window.removeEventListener('focus', handleFocus)
    }
  }, [providedAlerts, token, loadAlerts])

  async function handleAcknowledge(alertId) {
    if (inFlightRef.current.has(alertId)) return
    const current = ackStates[alertId]
    if (current?.status === 'acknowledged') return

    inFlightRef.current.add(alertId)
    setAckStates((prev) => ({
      ...prev,
      [alertId]: { status: 'sending', error: '', acknowledgedAt: null },
    }))

    try {
      const ack = await acknowledgeAlert(alertId, token)
      setAckStates((prev) => ({
        ...prev,
        [alertId]: {
          status: 'acknowledged',
          error: '',
          acknowledgedAt: ack?.created_at ?? new Date().toISOString(),
        },
      }))
    } catch (err) {
      let message = err?.message || 'Could not record acknowledgement.'
      if (err?.status === 404) {
        message = 'This alert is not available to you.'
      }
      setAckStates((prev) => ({
        ...prev,
        [alertId]: {
          status: 'error',
          error: message,
          acknowledgedAt: null,
        },
      }))
    } finally {
      inFlightRef.current.delete(alertId)
    }
  }

  async function handleRequestAssistance(event, alertId) {
    event.preventDefault()
    const current = assistStates[alertId]
    if (current?.status === 'sending' || current?.status === 'sent') return

    const note = (assistNotes[alertId] ?? '').trim()
    setAssistStates((prev) => ({
      ...prev,
      [alertId]: { status: 'sending', error: '' },
    }))
    try {
      await requestAssistance(alertId, note, token)
      setAssistStates((prev) => ({
        ...prev,
        [alertId]: { status: 'sent', error: '' },
      }))
      setAssistOpen((prev) => ({ ...prev, [alertId]: false }))
    } catch (err) {
      let message = err?.message || 'Could not send assistance request.'
      if (err?.status === 404) {
        message = 'This alert is not available to you.'
      }
      setAssistStates((prev) => ({
        ...prev,
        [alertId]: { status: 'error', error: message },
      }))
    }
  }

  return (
    <section className="card space-y-4" aria-labelledby="active-alerts-heading">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-1">
          <h2 id="active-alerts-heading" className="text-[22px] font-bold leading-[1.25] text-text">
            Active alerts
          </h2>
          <p className="text-sm text-text-muted">
            Shown in this app to people in your zone and to campus-wide alerts.
          </p>
        </div>
        {token && providedAlerts === null && (
          <button
            type="button"
            onClick={() => loadAlerts({ silent: false })}
            className="btn btn--secondary text-xs"
          >
            Refresh
          </button>
        )}
      </div>

      {newAlertNotice && (
        <div role="status" className="feedback--info flex items-center justify-between gap-2 text-sm">
          <span>{newAlertNotice}</span>
          <button
            type="button"
            onClick={() => setNewAlertNotice('')}
            className="text-xs underline"
          >
            Dismiss
          </button>
        </div>
      )}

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
          <p className="text-base text-text">No active alerts for your zone right now.</p>
          <p className="mt-1 text-sm text-text-muted">
            New in-app alerts for your zone or campus-wide will appear here.
          </p>
        </div>
      )}

      {!loading && !loadError && alerts.length > 0 && (
        <ul className="space-y-4">
          {alerts.map((alert) => {
            const isCritical = String(alert.severity || '').toLowerCase() === 'critical'
            const localState = ackStates[alert.id]
            const isSending = localState?.status === 'sending'
            const isAcknowledged =
              localState?.status === 'acknowledged' || Boolean(alert.acknowledged)
            const ackTimestamp = localState?.acknowledgedAt ?? alert.acknowledged_at
            const ackError = localState?.status === 'error' ? localState.error : ''
            const borderColor = LEFT_BORDER_COLOR[String(alert.severity || '').toLowerCase()]

            return (
              <li
                key={alert.id}
                className="overflow-hidden rounded-[8px] border border-line bg-surface-raised"
                style={
                  isCritical || !borderColor
                    ? undefined
                    : { borderLeftWidth: '4px', borderLeftColor: borderColor }
                }
              >
                {isCritical && (
                  <div
                    role="alert"
                    className="flex items-center gap-2 px-4 py-3 text-sm font-bold uppercase tracking-wide text-white"
                    style={{ backgroundColor: 'var(--danger-bg)' }}
                  >
                    <svg
                      width="14"
                      height="14"
                      viewBox="0 0 12 12"
                      aria-hidden="true"
                      className="shrink-0"
                    >
                      <polygon
                        points="4,1 8,1 11,4 11,8 8,11 4,11 1,8 1,4"
                        fill="currentColor"
                      />
                    </svg>
                    <span>CRITICAL</span>
                  </div>
                )}

                <div className="space-y-3 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      {!isCritical && <SeverityBadge severity={alert.severity} />}
                      <h3 className="text-lg font-semibold capitalize text-text">
                        {alert.type}
                      </h3>
                    </div>
                    <span className="text-sm font-medium text-text-muted">
                      {formatScope(alert)}
                    </span>
                  </div>

                  <p className="max-w-[70ch] text-base text-text">{alert.instructions}</p>

                  <p className="text-sm text-text-muted">
                    Issued {formatTime(alert.created_at)}
                  </p>

                  {ackError && (
                    <div role="alert" className="feedback--error text-sm font-medium">
                      {ackError}
                    </div>
                  )}

                  <div className="flex flex-wrap items-center gap-3">
                    {isAcknowledged ? (
                      <div
                        className="inline-flex items-center gap-2 text-sm font-semibold"
                        style={{ color: 'var(--success-text)' }}
                      >
                        <svg
                          width="16"
                          height="16"
                          viewBox="0 0 12 12"
                          aria-hidden="true"
                          className="shrink-0"
                        >
                          <path
                            d="M2.5 6.2 5 8.7 9.5 3.5"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="1.8"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                        <span>
                          Acknowledged
                          {ackTimestamp ? ` · ${formatTime(ackTimestamp)}` : ''}
                        </span>
                      </div>
                    ) : (
                      <button
                        type="button"
                        disabled={isSending}
                        aria-busy={isSending || undefined}
                        onClick={() => handleAcknowledge(alert.id)}
                        className="btn btn--primary w-full text-base sm:w-auto"
                      >
                        {isSending ? 'Sending…' : 'Acknowledge'}
                      </button>
                    )}

                    {assistStates[alert.id]?.status === 'sent' ? (
                      <span
                        className="text-sm font-semibold"
                        style={{ color: 'var(--info-text)' }}
                      >
                        Assistance requested
                      </span>
                    ) : (
                      <button
                        type="button"
                        onClick={() =>
                          setAssistOpen((prev) => ({
                            ...prev,
                            [alert.id]: !prev[alert.id],
                          }))
                        }
                        className="btn btn--secondary text-sm"
                      >
                        Request assistance
                      </button>
                    )}
                  </div>

                  {assistStates[alert.id]?.error && (
                    <div role="alert" className="feedback--error text-sm font-medium">
                      {assistStates[alert.id].error}
                    </div>
                  )}

                  {assistOpen[alert.id] && assistStates[alert.id]?.status !== 'sent' && (
                    <form
                      onSubmit={(event) => handleRequestAssistance(event, alert.id)}
                      noValidate
                      className="space-y-2 rounded-[6px] border border-line bg-surface p-3"
                    >
                      <label
                        htmlFor={`assist-note-${alert.id}`}
                        className="block text-sm font-medium text-text"
                      >
                        Assistance note (optional)
                      </label>
                      <textarea
                        id={`assist-note-${alert.id}`}
                        rows={2}
                        maxLength={ASSIST_NOTE_MAX}
                        value={assistNotes[alert.id] ?? ''}
                        disabled={assistStates[alert.id]?.status === 'sending'}
                        onChange={(event) =>
                          setAssistNotes((prev) => ({
                            ...prev,
                            [alert.id]: event.target.value.slice(0, ASSIST_NOTE_MAX),
                          }))
                        }
                        className="block min-h-[72px] w-full rounded-[6px] border border-line bg-surface-raised p-2.5 text-sm text-text"
                      />
                      <p className="text-xs text-text-muted">
                        {(assistNotes[alert.id] ?? '').length} / {ASSIST_NOTE_MAX} characters
                      </p>
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="submit"
                          disabled={assistStates[alert.id]?.status === 'sending'}
                          className="btn btn--primary text-sm"
                        >
                          {assistStates[alert.id]?.status === 'sending'
                            ? 'Sending…'
                            : 'Send request'}
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            setAssistOpen((prev) => ({ ...prev, [alert.id]: false }))
                          }
                          className="btn btn--secondary text-sm"
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
