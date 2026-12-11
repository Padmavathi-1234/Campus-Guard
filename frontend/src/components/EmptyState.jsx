export default function EmptyState({ title, description = '', className = '' }) {
  return (
    <div
      className={`rounded-lg border border-dashed border-line p-6 text-center ${className}`.trim()}
    >
      <p className="text-base text-text">{title}</p>
      {description && <p className="mt-1 text-sm text-text-muted">{description}</p>}
    </div>
  )
}

