import { useEffect, useState } from 'react'
import { getZones } from '../api/client.js'
import { getSafetyUpdates, publishSafetyUpdate } from '../api/endpoints.js'
import ZoneFilter from './ZoneFilter.jsx'

const TITLE_MAX = 120
const BODY_MAX = 1000

function formatScope(update, zoneNamesById) {
  if (update.campus_wide || update.zone_id === null || update.zone_id === undefined) {
    return 'Campus-wide'
  }
  return update.zone_name ?? zoneNamesById.get(update.zone_id) ?? `Zone #${update.zone_id}`
}

export default function SafetyUpdatesPanel({
  token,
  zones: providedZones = null,
  canPublish = false,
}) {
  const [zones, setZones] = useState(providedZones ?? [])
  const [updates, setUpdates] = useState([])
  const [filterZoneId, setFilterZoneId] = useState(null)
  const [isLoading, setIsLoading] = useState(Boolean(token))
  const [loadError, setLoadError] = useState('')

  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [scope, setScope] = useState('zone')
  const [zoneId, setZoneId] = useState('')
  const [formError, setFormError] = useState('')
  const [formSuccess, setFormSuccess] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  const zoneNamesById = new Map(zones.map((zone) => [zone.id, zone.name]))
  const effectiveZoneId = zoneId || (zones[0] ? String(zones[0].id) : '')

  useEffect(() => {
    if (providedZones !== null) {
      setZones(providedZones)
      return
    }
    if (!token || !canPublish) return
    let cancelled = false
    getZones(token)
      .then((list) => {
        if (!cancelled) setZones(Array.isArray(list) ? list : [])
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [canPublish, providedZones, token])

  useEffect(() => {
    if (!token) {
      setIsLoading(false)
      return
    }
    let cancelled = false
    setIsLoading(true)
    setLoadError('')

    getSafetyUpdates(token, canPublish ? filterZoneId : null)
      .then((rows) => {
        if (!cancelled) setUpdates(Array.isArray(rows) ? rows : [])
      })
      .catch((err) => {
        if (!cancelled) {
          setLoadError(err?.message || 'Could not load safety updates.')
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [canPublish, filterZoneId, token])

  async function handleSubmit(event) {
    event.preventDefault()
    if (isSubmitting) return

    const trimmedTitle = title.trim()
    const trimmedBody = body.trim()
    setFormSuccess('')

    if (!trimmedTitle) {
      setFormError('Enter a title for the safety update.')
      return
    }
    if (!trimmedBody) {
      setFormError('Enter safety instructions.')
      return
    }
    if (scope === 'zone' && !effectiveZoneId) {
      setFormError('Select a zone or choose Campus-wide.')
      return
    }

    setFormError('')
    setIsSubmitting(true)
    try {
      const created = await publishSafetyUpdate(
        {
          title: trimmedTitle,
          body: trimmedBody,
          campus_wide: scope === 'campus_wide',
          zone_id: scope === 'campus_wide' ? null : Number(effectiveZoneId),
        },
        token,
      )
      setUpdates((prev) => [created, ...prev])
      setTitle('')
      setBody('')
      setFormSuccess('Safety update published in this app.')
    } catch (err) {
      setFormError(err?.message || 'Could not publish safety update.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section
      aria-labelledby="safety-updates-heading"
      className="rounded-[8px] border border-line bg-surface p-6 text-text"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="safety-updates-heading" className="text-xl font-bold text-text">
            Safety updates
          </h2>
          <p className="text-xs text-text-muted">
            General guidance shown in this app. Separate from emergency alerts.
          </p>
        </div>
        <ZoneFilter
          isOperator={canPublish}
          zones={zones}
          value={filterZoneId}
          onChange={setFilterZoneId}
          id="safety-updates-zone-filter"
        />
      </div>

      {canPublish && (
        <form onSubmit={handleSubmit} noValidate className="mt-4 space-y-4 border-b border-line pb-6">
          {formError && (
            <div role="alert" className="feedback--error text-sm font-medium">
              {formError}
            </div>
          )}
          {formSuccess && (
            <div role="status" className="feedback--success text-sm font-medium">
              {formSuccess}
            </div>
          )}

          <div>
            <label htmlFor="safety-update-title" className="block text-sm font-medium text-text">
              Title
            </label>
            <input
              id="safety-update-title"
              name="title"
              type="text"
              maxLength={TITLE_MAX}
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
              required
            />
            <p className="mt-1 text-xs text-text-muted">
              {title.length} / {TITLE_MAX} characters
            </p>
          </div>

          <div>
            <label htmlFor="safety-update-body" className="block text-sm font-medium text-text">
              Instructions
            </label>
            <textarea
              id="safety-update-body"
              name="body"
              maxLength={BODY_MAX}
              rows={3}
              value={body}
              onChange={(event) => setBody(event.target.value)}
              className="mt-2 block min-h-[96px] w-full rounded-[6px] border border-line bg-surface-raised p-3 text-base text-text"
              required
            />
            <p className="mt-1 text-xs text-text-muted">
              {body.length} / {BODY_MAX} characters
            </p>
          </div>

          <fieldset className="space-y-2">
            <legend className="text-sm font-medium text-text">Scope</legend>
            <div className="flex flex-wrap gap-4">
              <label className="inline-flex items-center gap-2 text-sm text-text">
                <input
                  type="radio"
                  name="safety-update-scope"
                  value="zone"
                  checked={scope === 'zone'}
                  onChange={() => setScope('zone')}
                />
                This zone
              </label>
              <label className="inline-flex items-center gap-2 text-sm text-text">
                <input
                  type="radio"
                  name="safety-update-scope"
                  value="campus_wide"
                  checked={scope === 'campus_wide'}
                  onChange={() => setScope('campus_wide')}
                />
                Campus-wide
              </label>
            </div>
            {scope === 'zone' && (
              <div>
                <label htmlFor="safety-update-zone" className="block text-sm font-medium text-text">
                  Zone
                </label>
                <select
                  id="safety-update-zone"
                  value={effectiveZoneId}
                  onChange={(event) => setZoneId(event.target.value)}
                  className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
                >
                  {zones.map((zone) => (
                    <option key={zone.id} value={String(zone.id)}>
                      {zone.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </fieldset>

          <button
            type="submit"
            disabled={isSubmitting}
            aria-busy={isSubmitting || undefined}
            className="btn btn--primary text-base"
          >
            {isSubmitting ? 'Saving…' : 'Publish safety update'}
          </button>
        </form>
      )}

      {isLoading && (
        <p className="mt-4 text-sm text-text-muted">Loading safety updates…</p>
      )}

      {!isLoading && loadError && (
        <div role="alert" className="feedback--error mt-4 text-sm font-medium">
          {loadError}
        </div>
      )}

      {!isLoading && !loadError && updates.length === 0 && (
        <p className="mt-4 text-sm text-text-muted">No safety updates right now.</p>
      )}

      {!isLoading && !loadError && updates.length > 0 && (
        <ul className="mt-4 space-y-3">
          {updates.map((update) => (
            <li
              key={update.id}
              className="rounded-[8px] border border-line bg-surface-raised p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-text">{update.title}</h3>
                <span className="rounded-full border border-line px-2.5 py-0.5 text-xs text-text-muted">
                  {formatScope(update, zoneNamesById)}
                </span>
              </div>
              <p className="mt-2 text-sm text-text">{update.body}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
