export default function ErrorBanner({ message, onRetry = null, className = '' }) {
  if (!message) return null

  return (
    <div
      role="alert"
      className={`feedback--error flex flex-wrap items-center justify-between gap-3 text-sm ${className}`.trim()}
    >
      <div className="flex items-center gap-2">
        <svg
          width="16"
          height="16"
          viewBox="0 0 16 16"
          aria-hidden="true"
          className="shrink-0"
        >
          <circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path d="M8 4.5v4.5M8 11.2v.6" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
        </svg>
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="btn btn--secondary text-xs"
        >
          Try again
        </button>
      )}
    </div>
  )
}

