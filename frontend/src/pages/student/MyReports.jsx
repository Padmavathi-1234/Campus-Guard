import { useCallback, useEffect, useState } from 'react'
import { getMyIncidents } from '../../api/incidents.js'
import SeverityBadge from '../../components/SeverityBadge.jsx'
import StatusBadge from '../../components/StatusBadge.jsx'

const STATUS_NOTES = {
  pending: 'Waiting for review by an operator.',
  approved: 'Reviewed. An operator can now decide whether to create an alert.',
  rejected: 'Closed after operator review.',
  duplicate: 'Grouped with an existing report.',
}

function formatTime(isoString) {
  if (!isoString) return ''
  const parsed = new Date(isoString)
  if (Number.isNaN(parsed.getTime())) return isoString
  return parsed.toLocaleString()
}

export default function MyReports({ token, reports: providedReports = null, refreshKey = 0 }) {
  const [reports, setReports] = useState(providedReports ?? [])
  const [loading, setLoading] = useState(providedReports === null && Boolean(token))
  const [error, setError] = useState('')

  const loadReports = useCallback(() => {
    if (!token || providedReports !== null) return
    setLoading(true)
    setError('')
    getMyIncidents(token)
      .then((list) => setReports(Array.isArray(list) ? list : []))
      .catch((err) => setError(err.message || 'Could not load your reports.'))
      .finally(() => setLoading(false))
  }, [providedReports, token])

  useEffect(() => {
    if (providedReports !== null) {
      setReports(providedReports)
      setLoading(false)
      return
    }
    loadReports()
  }, [providedReports, refreshKey, loadReports])

  return (
    <section className="card" aria-labelledby="my-reports-title">
      <h2 id="my-reports-title" className="text-xl font-bold text-text">
        My reports
      </h2>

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
            onClick={loadReports}
            className="btn btn--secondary text-xs"
          >
            Try again
          </button>
        </div>
      )}

      {!loading && !error && reports.length === 0 && (
        <div className="mt-4 rounded-lg border border-dashed border-line p-6 text-center">
          <p className="text-base text-text">You have not submitted any reports yet.</p>
          <p className="mt-1 text-sm text-text-muted">
            Use the report form to send an incident to an operator for review.
          </p>
        </div>
      )}

      {!loading && !error && reports.length > 0 && (
        <ul className="mt-4 space-y-3">
          {reports.map((report) => {
            const note = STATUS_NOTES[report.status] ?? STATUS_NOTES.pending
            return (
              <li
                key={report.id}
                className="rounded-lg border border-line bg-surface-raised p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-base font-bold capitalize text-text">{report.type}</span>
                    <SeverityBadge severity={report.suggested_severity} />
                  </div>
                  <StatusBadge status={report.status} />
                </div>
                <p className="mt-2 text-sm text-text-muted">
                  {(report.zone_name ?? `Zone #${report.zone_id}`)} — {report.location_detail}
                </p>
                <p className="mt-1 text-sm text-text">{note}</p>
                <p className="mt-2 text-xs text-text-muted">{formatTime(report.created_at)}</p>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
