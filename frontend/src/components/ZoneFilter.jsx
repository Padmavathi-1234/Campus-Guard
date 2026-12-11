export default function ZoneFilter({
  isOperator = false,
  zones = [],
  value = null,
  onChange,
  id = 'operator-zone-filter',
}) {
  if (!isOperator) return null

  return (
    <div className="flex items-center gap-2">
      <label htmlFor={id} className="text-xs font-medium text-text-muted">
        Filter by zone
      </label>
      <select
        id={id}
        value={value === null || value === undefined ? '' : String(value)}
        onChange={(event) => {
          const next = event.target.value
          if (onChange) {
            onChange(next ? Number(next) : null)
          }
        }}
        className="h-9 rounded-[6px] border border-line bg-surface-raised px-2.5 text-sm text-text"
      >
        <option value="">All zones</option>
        {zones.map((zone) => (
          <option key={zone.id} value={String(zone.id)}>
            {zone.name}
          </option>
        ))}
      </select>
    </div>
  )
}
