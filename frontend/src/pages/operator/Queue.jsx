import { useCallback, useEffect, useState } from 'react'
import { getZones } from '../../api/client.js'
import { getPendingIncidents } from '../../api/incidents.js'
import SeverityBadge from '../../components/SeverityBadge.jsx'
import StatusBadge from '../../components/StatusBadge.jsx'
import ZoneFilter from '../../components/ZoneFilter.jsx'

function formatTime(isoString) {
  if (!isoString) return ''
  const parsed = new Date(isoString)
  if (Number.isNaN(parsed.getTime())) return isoString
  return parsed.toLocaleString()
}

export default function Queue({
  token,
  items: providedItems = null,
  refreshKey = 0,
  selectedId = null,
  onSelect = null,
  onItemsLoaded = null,
}) {
  const [items, setItems] = useState(providedItems ?? [])
  const [zones, setZones] = useState([])
  const [zoneId, setZoneId] = useState(null)
  const [loading, setLoading] = useState(providedItems === null && Boolean(token))
  const [error, setError] = useState('')

  useEffect(() => {
    if (!token || providedItems !== null) return
    let cancelled = false
    getZones(token)
      .then((list) => {
        if (!cancelled) setZones(Array.isArray(list) ? list : [])
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [providedItems, token])

  const loadQueue = useCallback(() => {
    if (!token || providedItems !== null) return
    setLoading(true)
    setError('')
    getPendingIncidents(token, 'pending', zoneId)
      .then((list) => {
        const next = Array.isArray(list) ? list : []
        setItems(next)
        if (onItemsLoaded) onItemsLoaded(next)
      })
      .catch((err) => setError(err.message || 'Could not load verification queue.'))
      .finally(() => setLoading(false))
  }, [onItemsLoaded, providedItems, token, zoneId])

  useEffect(() => {
    if (providedItems !== null) {
      setItems(providedItems)
      setLoading(false)
      return
    }
    loadQueue()
  }, [providedItems, loadQueue, refreshKey])

  return (
    <section className="card" aria-labelledby="queue-title">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="queue-title" className="text-xl font-bold text-text">
          Verification queue
        </h2>
        {providedItems === null && token && (
          <ZoneFilter
            isOperator
            zones={zones}
            value={zoneId}
            onChange={setZoneId}
            id="queue-zone-filter"
          />
        )}
      </div>

      {loading && (
        <p role="status" className="mt-4 text-sm text-text-muted">
          Loading…
        </p>
      )}

      {error && (
        <div
          role="alert"
          className="feedback--error mt-4 flex items-center justify-between gap-3 text-sm"
        >
          <span>{error}</span>
          <button
            type="button"
            onClick={loadQueue}
            className="btn btn--secondary text-xs"
          >
            Try again
          </button>
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <div className="mt-4 rounded-lg border border-dashed border-line p-6 text-center">
          <p className="text-base text-text">No reports are waiting for review.</p>
          <p className="mt-1 text-sm text-text-muted">
            New student and staff submissions appear here as pending.
          </p>
        </div>
      )}

      {!loading && !error && items.length > 0 && (
        <ul className="mt-4 space-y-3">
          {items.map((item) => {
            const isSelected = selectedId === item.id
            return (
              <li
                key={item.id}
                className={`rounded-lg border p-4 ${
                  isSelected
                    ? 'border-shout bg-surface-raised'
                    : 'border-line bg-surface-raised'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-base font-bold capitalize text-text">{item.type}</span>
                    <SeverityBadge severity={item.suggested_severity} />
                  </div>
                  <StatusBadge status={item.status} />
                </div>
                <p className="mt-2 text-sm text-text-muted">
                  {(item.zone_name ?? `Zone #${item.zone_id}`)} — {item.location_detail}
                </p>
                <p className="mt-1 text-sm text-text">{item.description}</p>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                  <p className="text-xs text-text-muted">
                    Reported by {item.reporter_name} ({item.reporter_role}) · {formatTime(item.created_at)}
                  </p>
                  {onSelect && (
                    <button
                      type="button"
                      onClick={() => onSelect(item)}
                      className="btn btn--secondary text-xs"
                    >
                      {isSelected ? 'Selected' : 'Review'}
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
