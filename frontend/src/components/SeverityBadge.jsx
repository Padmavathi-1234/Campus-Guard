const SEVERITY_STYLES = {
  low: {
    label: 'LOW',
    style: { color: '#7DD3FC', backgroundColor: '#0C4A6E' },
    shape: 'circle',
  },
  medium: {
    label: 'MEDIUM',
    style: { color: '#FDBA74', backgroundColor: '#431407' },
    shape: 'triangle',
  },
  high: {
    label: 'HIGH',
    style: { color: '#FCA5A5', backgroundColor: '#450A0A' },
    shape: 'diamond',
  },
  critical: {
    label: 'CRITICAL',
    style: { color: '#FFFFFF', backgroundColor: '#B91C1C' },
    shape: 'octagon',
  },
}

function SeverityIcon({ shape }) {
  if (shape === 'triangle') {
    return (
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
        <polygon points="6,1.5 11,10.5 1,10.5" fill="currentColor" />
      </svg>
    )
  }
  if (shape === 'diamond') {
    return (
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
        <polygon points="6,1 11,6 6,11 1,6" fill="currentColor" />
      </svg>
    )
  }
  if (shape === 'octagon') {
    return (
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
        <polygon points="4,1 8,1 11,4 11,8 8,11 4,11 1,8 1,4" fill="currentColor" />
      </svg>
    )
  }
  return (
    <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" className="shrink-0">
      <circle cx="6" cy="6" r="4.5" fill="currentColor" />
    </svg>
  )
}

export default function SeverityBadge({ severity }) {
  const key = String(severity || 'low').toLowerCase()
  const config = SEVERITY_STYLES[key] ?? SEVERITY_STYLES.low

  return (
    <span
      className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide"
      style={config.style}
    >
      <SeverityIcon shape={config.shape} />
      <span>{config.label}</span>
    </span>
  )
}
