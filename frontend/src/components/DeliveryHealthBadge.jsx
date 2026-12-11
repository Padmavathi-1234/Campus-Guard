/**
 * Operator-only delivery health summary for an alert (P5 [DLQ]).
 * Counts reflect in-app delivery records only.
 */
export default function DeliveryHealthBadge({ counts }) {
  if (!counts) return null

  const delivered = counts.delivered ?? counts.DELIVERED ?? counts.delivered_local ?? 0
  const retrying = counts.failed ?? counts.FAILED ?? counts.retrying ?? 0
  const dead = counts.dead ?? counts.DEAD ?? 0
  const cancelled = counts.cancelled ?? counts.CANCELLED ?? 0

  return (
    <div
      className="flex flex-wrap items-center gap-2 text-xs font-semibold"
      aria-label="In-app delivery health"
    >
      <span
        className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 uppercase tracking-wide"
        style={{ color: '#4ADE80', backgroundColor: '#052E16' }}
      >
        Delivered: {delivered}
      </span>
      <span
        className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 uppercase tracking-wide"
        style={{ color: '#FDBA74', backgroundColor: '#431407' }}
      >
        Retrying: {retrying}
      </span>
      <span
        className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 uppercase tracking-wide"
        style={
          dead > 0
            ? { color: '#FFFFFF', backgroundColor: '#B91C1C' }
            : { color: '#A3A3A3', backgroundColor: '#262626', border: '1px solid #525252' }
        }
      >
        Dead: {dead}
      </span>
      {cancelled > 0 && (
        <span
          className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 uppercase tracking-wide"
          style={{ color: '#A3A3A3', backgroundColor: '#171717', border: '1px solid #525252' }}
        >
          Cancelled: {cancelled}
        </span>
      )}
    </div>
  )
}
