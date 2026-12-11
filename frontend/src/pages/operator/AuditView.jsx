import { useCallback, useEffect, useState } from 'react'
import { getAuditLogs } from '../../api/endpoints.js'
import EmptyState from '../../components/EmptyState.jsx'
import ErrorBanner from '../../components/ErrorBanner.jsx'

const PAGE_SIZE = 25

function formatTime(isoString) {
  if (!isoString) return ''
  const parsed = new Date(isoString)
  if (Number.isNaN(parsed.getTime())) return isoString
  return parsed.toLocaleString()
}

export default function AuditView({ token, items: providedItems = null }) {
  const [items, setItems] = useState(providedItems ?? [])
  const [entityFilter, setEntityFilter] = useState('')
  const [actionFilter, setActionFilter] = useState('')
  const [page, setPage] = useState(0)
  const [loading, setLoading] = useState(providedItems === null && Boolean(token))
  const [error, setError] = useState('')

  const loadAudit = useCallback(
    (nextPage = page, nextEntity = entityFilter, nextAction = actionFilter) => {
      if (!token || providedItems !== null) return
      setLoading(true)
      setError('')
      getAuditLogs(token, {
        entity: nextEntity.trim(),
        action: nextAction.trim(),
        limit: PAGE_SIZE,
        offset: nextPage * PAGE_SIZE,
      })
        .then((res) => {
          const list = Array.isArray(res) ? res : res?.items ?? []
          setItems(list)
        })
        .catch((err) => setError(err?.message || 'Could not load audit records.'))
        .finally(() => setLoading(false))
    },
    [actionFilter, entityFilter, page, providedItems, token],
  )

  useEffect(() => {
    if (providedItems !== null) {
      setItems(providedItems)
      setLoading(false)
      return
    }
    loadAudit(page, entityFilter, actionFilter)
  }, [providedItems, page, entityFilter, actionFilter, loadAudit])

  function handleFilterSubmit(event) {
    event.preventDefault()
    setPage(0)
    loadAudit(0, entityFilter, actionFilter)
  }

  return (
    <section className="card space-y-4" aria-labelledby="audit-log-title">
      <div>
        <h2 id="audit-log-title" className="text-xl font-bold text-text">
          Audit log
        </h2>
        <p className="text-sm text-text-muted">
          Append-only record of operator and system actions.
        </p>
      </div>

      <form onSubmit={handleFilterSubmit} className="flex flex-wrap items-end gap-3">
        <div className="space-y-1">
          <label htmlFor="audit-entity-filter" className="block text-sm font-medium text-text">
            Entity
          </label>
          <input
            id="audit-entity-filter"
            type="text"
            value={entityFilter}
            onChange={(event) => setEntityFilter(event.target.value)}
            placeholder="e.g. alert, incident"
            className="h-11 rounded-md border border-line bg-surface-raised px-3 text-base text-text"
          />
        </div>
        <div className="space-y-1">
          <label htmlFor="audit-action-filter" className="block text-sm font-medium text-text">
            Action
          </label>
          <input
            id="audit-action-filter"
            type="text"
            value={actionFilter}
            onChange={(event) => setActionFilter(event.target.value)}
            placeholder="e.g. alert.create"
            className="h-11 rounded-md border border-line bg-surface-raised px-3 text-base text-text"
          />
        </div>
        <button type="submit" className="btn btn--secondary text-sm">
          Apply filters
        </button>
      </form>

      {loading && (
        <p role="status" className="text-sm text-text-muted">
          Loading…
        </p>
      )}

      <ErrorBanner message={error} onRetry={() => loadAudit(page, entityFilter, actionFilter)} />

      {!loading && !error && items.length === 0 && (
        <EmptyState
          title="No audit records match these filters."
          description="Clear the filters or perform an action to see new records."
        />
      )}

      {!loading && !error && items.length > 0 && (
        <>
          <div className="overflow-x-auto rounded-md border border-line">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-line bg-surface-raised text-xs uppercase tracking-wide text-text-muted">
                  <th className="px-3 py-2">Time</th>
                  <th className="px-3 py-2">Actor</th>
                  <th className="px-3 py-2">Action</th>
                  <th className="px-3 py-2">Entity</th>
                  <th className="px-3 py-2">Entity ID</th>
                </tr>
              </thead>
              <tbody>
                {items.map((row) => (
                  <tr key={row.id} className="border-b border-line last:border-b-0">
                    <td className="whitespace-nowrap px-3 py-2 text-text-muted">
                      {formatTime(row.created_at)}
                    </td>
                    <td className="px-3 py-2 text-text">
                      {row.actor_name ?? (row.actor_id ? `User #${row.actor_id}` : 'System')}
                    </td>
                    <td className="px-3 py-2 font-mono text-xs text-text">{row.action}</td>
                    <td className="px-3 py-2 text-text">{row.entity}</td>
                    <td className="px-3 py-2 text-text-muted">{row.entity_id ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              disabled={page === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              className="btn btn--secondary text-xs"
            >
              Previous
            </button>
            <span className="text-xs text-text-muted">Page {page + 1}</span>
            <button
              type="button"
              disabled={items.length < PAGE_SIZE}
              onClick={() => setPage((p) => p + 1)}
              className="btn btn--secondary text-xs"
            >
              Next
            </button>
          </div>
        </>
      )}
    </section>
  )
}
