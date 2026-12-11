const STATUS_STYLES = {
  pending: {
    label: 'PENDING',
    style: { color: '#E5E5E5', backgroundColor: '#262626', border: '1px solid #525252' },
    icon: 'clock',
  },
  approved: {
    label: 'APPROVED',
    style: { color: '#4ADE80', backgroundColor: '#052E16', border: '1px solid transparent' },
    icon: 'check',
  },
  rejected: {
    label: 'REJECTED',
    style: { color: '#A3A3A3', backgroundColor: '#171717', border: '1px solid #525252' },
    icon: 'cross',
  },
  duplicate: {
    label: 'DUPLICATE',
    style: { color: '#A3A3A3', backgroundColor: 'transparent', border: '1px dashed #737373' },
    icon: 'copy',
  },
}

function StatusIcon({ type }) {
  if (type === 'check') {
    return (
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
        <path
          d="M2.5 6.2 5 8.7 9.5 3.5"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    )
  }
  if (type === 'cross') {
    return (
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
        <path
          d="M3 3l6 6M9 3 3 9"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
      </svg>
    )
  }
  if (type === 'copy') {
    return (
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
        <rect x="4" y="4" width="6" height="6" fill="none" stroke="currentColor" strokeWidth="1.4" />
        <path d="M2 8V2h6" fill="none" stroke="currentColor" strokeWidth="1.4" />
      </svg>
    )
  }
  return (
    <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
      <circle cx="6" cy="6" r="4.5" fill="none" stroke="currentColor" strokeWidth="1.4" />
      <path d="M6 3.5V6l1.7 1.2" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  )
}

export default function StatusBadge({ status }) {
  const key = String(status || 'pending').toLowerCase()
  const config = STATUS_STYLES[key] ?? STATUS_STYLES.pending

  return (
    <span
      className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide"
      style={config.style}
    >
      <StatusIcon type={config.icon} />
      <span>{config.label}</span>
    </span>
  )
}
