import { useCallback, useEffect, useState } from 'react'
import { getDeadLetters, redriveDeadLetter } from '../../api/endpoints.js'
import EmptyState from '../../components/EmptyState.jsx'
import ErrorBanner from '../../components/ErrorBanner.jsx'

function formatTime(isoString) {
  if (!isoString) return ''
  const parsed = new Date(isoString)
  if (Number.isNaN(parsed.getTime())) return isoString
  return parsed.toLocaleString()
}

export default function DeadLetters({ token, items: providedItems = null }) {
  const [items, setItems] = useState(providedItems ?? [])
  const [loading, setLoading] = useState(providedItems === null && Boolean(token))
  const [loadError, setLoadError] = useState('')
  const [confirmingId, setConfirmingId] = useState(null)
  const [inFlightId, setInFlightId] = useState(null)
  const [actionError, setActionError] = useState('')
  const [actionSuccess, setActionSuccess] = useState('')

  const loadDeadLetters = useCallback(() => {
    if (!token || providedItems !== null) return
    setLoading(true)
    setLoadError('')
    getDeadLetters(token, { status: 'open' })
      .then((res) => {
        const list = Array.isArray(res) ? res : res?.items ?? []
        setItems(list)
      })
      .catch((err) => setLoadError(err?.message || 'Could not load dead letters.'))
      .finally(() => setLoading(false))
  }, [providedItems, token])

  useEffect(() => {
    if (providedItems !== null) {
      setItems(providedItems)
      setLoading(false)
      return
    }
    loadDeadLetters()
  }, [providedItems, loadDeadLetters])

  async function handleConfirmRedrive(deadLetterId) {
    if (!token) return
    setInFlightId(deadLetterId)
    setActionError('')
    setActionSuccess('')

    try {
      await redriveDeadLetter(deadLetterId, token)
      setConfirmingId(null)
      setItems((prev) => prev.filter((item) => item.id !== deadLetterId))
      setActionSuccess('Delivery queued for redrive.')
    } catch (err) {
      setConfirmingId(null)
      setActionError(err?.message || 'Could not redrive dead letter.')
    } finally {
      setInFlightId(null)
    }
  }

  return (
    <section className="card space-y-4" aria-labelledby="dead-letters-title">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 id="dead-letters-title" className="text-xl font-bold text-text">
            Dead letters
          </h2>
          <p className="text-sm text-text-muted">
            In-app deliveries that exhausted retry attempts. Redrive only re-queues an already approved alert.
          </p>
        </div>
        {token && providedItems === null && (
          <button
            type="button"
            onClick={loadDeadLetters}
            className="btn btn--secondary text-xs"
          >
            Refresh
          </button>
        )}
      </div>

      {loading && (
        <p role="status" className="text-sm text-text-muted">
          Loading…
        </p>
      )}

      <ErrorBanner message={loadError} onRetry={loadDeadLetters} />
      <ErrorBanner message={actionError} />

      {actionSuccess && (
        <p role="status" className="feedback--success text-sm">
          {actionSuccess}
        </p>
      )}

      {!loading && !loadError && items.length === 0 && (
        <EmptyState
          title="No open dead letters."
          description="Failed in-app deliveries that exhaust retries appear here for operator redrive."
        />
      )}

      {!loading && !loadError && items.length > 0 && (
        <ul className="space-y-3">
          {items.map((item) => {
            const isConfirming = confirmingId === item.id
            const isInFlight = inFlightId === item.id
            const recipientLabel =
              item.user_name ?? item.recipient_name ?? `User #${item.user_id}`
            const errorText = item.final_error ?? item.last_error ?? 'Delivery failed.'

            return (
              <li
                key={item.id}
                className="space-y-2 rounded-lg border border-line bg-surface-raised p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-base font-bold text-text">
                      Alert #{item.alert_id}
                      {item.alert_type ? ` (${item.alert_type})` : ''}
                    </span>
                    <span className="rounded-full border border-line px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide text-text-muted">
                      {item.channel ?? 'in_app'}
                    </span>
                  </div>
                  <span className="text-xs font-semibold text-text-muted">
                    Attempts: {item.attempt_count}
                  </span>
                </div>

                <p className="text-sm text-text-muted">
                  Recipient: {recipientLabel}
                </p>

                <p className="text-sm" style={{ color: '#FCA5A5' }}>
                  Last error: {errorText}
                </p>

                {item.created_at && (
                  <p className="text-xs text-text-muted">
                    Recorded: {formatTime(item.created_at)}
                  </p>
                )}

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  {isConfirming ? (
                    <>
                      <span className="text-sm text-text">
                        Re-queue this delivery?
                      </span>
                      <button
                        type="button"
                        disabled={isInFlight}
                        aria-busy={isInFlight ? 'true' : undefined}
                        onClick={() => handleConfirmRedrive(item.id)}
                        className="btn btn--primary text-sm"
                      >
                        {isInFlight ? 'Sending…' : 'Confirm redrive'}
                      </button>
                      <button
                        type="button"
                        disabled={isInFlight}
                        onClick={() => setConfirmingId(null)}
                        className="btn btn--secondary text-sm"
                      >
                        Cancel
                      </button>
                    </>
                  ) : (
                    <button
                      type="button"
                      disabled={isInFlight}
                      onClick={() => {
                        setActionError('')
                        setActionSuccess('')
                        setConfirmingId(item.id)
                      }}
                      className="btn btn--secondary text-sm"
                    >
                      Redrive
                    </button>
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
