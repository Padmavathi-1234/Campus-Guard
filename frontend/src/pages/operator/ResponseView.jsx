import { useCallback, useEffect, useState } from 'react'
import { getAlertResponses, handleAssistanceRequest } from '../../api/endpoints.js'
import DeliveryHealthBadge from '../../components/DeliveryHealthBadge.jsx'

function formatTime(isoString) {
  if (!isoString) return ''
  const parsed = new Date(isoString)
  if (Number.isNaN(parsed.getTime())) return isoString
  return parsed.toLocaleString()
}

const DELIVERY_STATUS_LABELS = [
  { key: 'delivered', label: 'Delivered' },
  { key: 'pending', label: 'Pending' },
  { key: 'failed', label: 'Retrying' },
  { key: 'dead', label: 'Dead letter' },
  { key: 'cancelled', label: 'Cancelled' },
]

export default function ResponseView({
  alertId,
  token,
  user = null,
  responses: providedResponses = null,
  refreshKey = 0,
}) {
  const isForbiddenRole = Boolean(user?.role && user.role !== 'operator')
  const [data, setData] = useState(providedResponses)
  const [loading, setLoading] = useState(
    !isForbiddenRole && providedResponses === null && Boolean(token && alertId),
  )
  const [error, setError] = useState('')
  const [handlingId, setHandlingId] = useState(null)
  const [assistError, setAssistError] = useState('')

  const loadResponses = useCallback(() => {
    if (isForbiddenRole || !token || !alertId || providedResponses !== null) return
    setLoading(true)
    setError('')
    getAlertResponses(alertId, token)
      .then((payload) => setData(payload))
      .catch((err) => setError(err?.message || 'Could not load responses.'))
      .finally(() => setLoading(false))
  }, [alertId, isForbiddenRole, providedResponses, token])

  useEffect(() => {
    if (isForbiddenRole) return
    if (providedResponses !== null) {
      setData(providedResponses)
      setLoading(false)
      return
    }
    loadResponses()
  }, [isForbiddenRole, providedResponses, refreshKey, loadResponses])

  if (isForbiddenRole) {
    return (
      <div role="alert" className="feedback--error text-sm font-medium">
        Only operators can view response counts.
      </div>
    )
  }

  const counts = data?.delivery_counts ?? {}
  const updates = Array.isArray(data?.updates) ? data.updates : []
  const assistanceRequests = Array.isArray(data?.assistance_requests)
    ? data.assistance_requests
    : []

  async function onMarkHandled(requestId) {
    if (handlingId !== null) return
    setAssistError('')
    setHandlingId(requestId)
    try {
      const updated = await handleAssistanceRequest(requestId, token)
      setData((prev) => {
        if (!prev) return prev
        const nextList = (prev.assistance_requests ?? []).map((item) =>
          item.id === requestId ? { ...item, ...updated } : item,
        )
        const nextOpen = nextList.filter((item) => item.status === 'open').length
        return {
          ...prev,
          open_assistance_count: nextOpen,
          assistance_requests: nextList,
        }
      })
    } catch (err) {
      setAssistError(err?.message || 'Could not mark request handled.')
    } finally {
      setHandlingId(null)
    }
  }

  return (
    <section className="glass space-y-4" aria-label={`Responses for alert ${alertId}`}>
      <div className="space-y-1">
        <h3 className="text-[18px] font-semibold text-text">Responses</h3>
        <p className="text-sm text-text-muted">
          Delivery counts show in-app records only.
        </p>
      </div>

      {loading && (
        <p role="status" className="text-sm text-text-muted">
          Loading…
        </p>
      )}

      {error && (
        <div
          role="alert"
          className="feedback--error flex items-center justify-between gap-3 text-sm"
        >
          <span>{error}</span>
          <button
            type="button"
            onClick={loadResponses}
            className="btn btn--secondary text-xs"
          >
            Try again
          </button>
        </div>
      )}

      {!loading && !error && data && (
        <>
          <DeliveryHealthBadge counts={counts} />
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <div className="rounded-[6px] border border-line bg-surface p-3">
              <p className="text-xs font-semibold uppercase text-text-muted">
                Acknowledgements
              </p>
              <p className="mt-1 text-2xl font-bold text-text">
                {data.acknowledgement_count ?? 0}
              </p>
            </div>
            <div className="rounded-[6px] border border-line bg-surface p-3">
              <p className="text-xs font-semibold uppercase text-text-muted">
                Open assistance
              </p>
              <p className="mt-1 text-2xl font-bold text-text">
                {data.open_assistance_count ?? 0}
              </p>
            </div>
            {DELIVERY_STATUS_LABELS.map(({ key, label }) => (
              <div
                key={key}
                className="rounded-[6px] border border-line bg-surface p-3"
              >
                <p className="text-xs font-semibold uppercase text-text-muted">
                  {label}
                </p>
                <p className="mt-1 text-2xl font-bold text-text">
                  {counts[key] ?? 0}
                </p>
              </div>
            ))}
          </div>

          <div className="space-y-2">
            <h4 className="text-sm font-semibold text-text">Updates</h4>
            {updates.length === 0 ? (
              <p className="text-sm text-text-muted">No updates posted yet.</p>
            ) : (
              <ul className="space-y-2">
                {updates.map((item) => (
                  <li
                    key={item.id}
                    className="rounded-[6px] border border-line bg-surface p-3 text-sm text-text"
                  >
                    <p>{item.message}</p>
                    <p className="mt-1 text-xs text-text-muted">
                      {formatTime(item.created_at)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {assistanceRequests.length > 0 && (
            <div className="space-y-2">
              <h4 className="text-sm font-semibold text-text">Assistance requests</h4>
              {assistError && (
                <div role="alert" className="feedback--error text-sm font-medium">
                  {assistError}
                </div>
              )}
              <ul className="space-y-2">
                {assistanceRequests.map((req) => (
                  <li
                    key={req.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-[6px] border border-line bg-surface p-3 text-sm text-text"
                  >
                    <div>
                      <p className="font-semibold">
                        {req.user_name ?? `User #${req.user_id}`}{' '}
                        <span className="text-xs font-normal uppercase text-text-muted">
                          ({req.status})
                        </span>
                      </p>
                      {req.note && <p className="mt-1 text-text">{req.note}</p>}
                      <p className="mt-1 text-xs text-text-muted">
                        {formatTime(req.created_at)}
                      </p>
                    </div>
                    {req.status === 'open' && (
                      <button
                        type="button"
                        disabled={handlingId === req.id}
                        onClick={() => onMarkHandled(req.id)}
                        className="btn btn--secondary text-xs"
                      >
                        {handlingId === req.id ? 'Saving…' : 'Mark handled'}
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </section>
  )
}
