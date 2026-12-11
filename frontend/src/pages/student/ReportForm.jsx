import { useEffect, useState } from 'react'
import { getZones, submitIncident } from '../../api/incidents.js'

const INCIDENT_TYPES = [
  { value: 'fire', label: 'Fire' },
  { value: 'medical', label: 'Medical' },
  { value: 'security', label: 'Security' },
  { value: 'flood', label: 'Flood' },
  { value: 'power', label: 'Power' },
  { value: 'other', label: 'Other' },
]

const SEVERITIES = [
  { value: 'low', label: 'LOW' },
  { value: 'medium', label: 'MEDIUM' },
  { value: 'high', label: 'HIGH' },
  { value: 'critical', label: 'CRITICAL' },
]

const LOCATION_MAX = 200
const DESCRIPTION_MAX = 1000

function counterColor(length, max) {
  if (length >= max) return '#FCA5A5'
  if (length >= Math.floor(max * 0.9)) return '#FDBA74'
  return '#A3A3A3'
}

export default function ReportForm({ token, user = null, zones: providedZones = null, onSubmitted }) {
  const [zones, setZones] = useState(providedZones ?? [])
  const [zonesLoading, setZonesLoading] = useState(providedZones === null && Boolean(token))
  const [zonesError, setZonesError] = useState('')

  const [type, setType] = useState('fire')
  const [zoneId, setZoneId] = useState(
    user?.zone_id ? String(user.zone_id) : providedZones?.[0]?.id ? String(providedZones[0].id) : '',
  )
  const [locationDetail, setLocationDetail] = useState('')
  const [description, setDescription] = useState('')
  const [suggestedSeverity, setSuggestedSeverity] = useState('medium')

  const [fieldErrors, setFieldErrors] = useState({})
  const [submitError, setSubmitError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const zoneLocked = Boolean(user && user.role !== 'operator' && user.zone_id)

  useEffect(() => {
    if (providedZones !== null) {
      setZones(providedZones)
      setZonesLoading(false)
      if (providedZones.length > 0 && !user?.zone_id) {
        setZoneId((prev) => prev || String(providedZones[0].id))
      }
      return
    }
    if (!token) return

    let active = true
    setZonesLoading(true)
    setZonesError('')
    getZones(token)
      .then((list) => {
        if (!active) return
        const safeList = Array.isArray(list) ? list : []
        setZones(safeList)
        if (!user?.zone_id && safeList.length > 0) {
          setZoneId((prev) => prev || String(safeList[0].id))
        }
      })
      .catch((err) => {
        if (!active) return
        setZonesError(err.message || 'Could not load zones.')
      })
      .finally(() => {
        if (active) setZonesLoading(false)
      })

    return () => {
      active = false
    }
  }, [providedZones, token, user?.zone_id])

  const lockedZoneName =
    zones.find((z) => String(z.id) === String(user?.zone_id))?.name ??
    (user?.zone_id ? `Zone #${user.zone_id}` : '')

  function validate() {
    const errors = {}
    const selectedZoneId = zoneLocked ? user.zone_id : Number(zoneId)
    if (!selectedZoneId || Number.isNaN(selectedZoneId)) {
      errors.zone_id = 'Select a campus zone.'
    }
    if (!locationDetail.trim()) {
      errors.location_detail = 'Enter a location detail.'
    } else if (locationDetail.length > LOCATION_MAX) {
      errors.location_detail = `Location detail must be ${LOCATION_MAX} characters or fewer.`
    }
    if (!description.trim()) {
      errors.description = 'Describe what is happening.'
    } else if (description.length > DESCRIPTION_MAX) {
      errors.description = `Description must be ${DESCRIPTION_MAX} characters or fewer.`
    }
    return errors
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setSubmitError('')
    setSuccessMessage('')

    const errors = validate()
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) {
      return
    }

    setSubmitting(true)
    try {
      const created = await submitIncident(
        {
          type,
          zone_id: zoneLocked ? Number(user.zone_id) : Number(zoneId),
          location_detail: locationDetail.trim(),
          description: description.trim(),
          suggested_severity: suggestedSeverity,
        },
        token,
      )
      setLocationDetail('')
      setDescription('')
      setFieldErrors({})
      setSuccessMessage('Report submitted (pending). It is waiting for review.')
      if (onSubmitted) {
        onSubmitted(created)
      }
    } catch (err) {
      setSubmitError(err.message || 'Could not submit the report.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="card" aria-labelledby="report-form-title">
      <h2 id="report-form-title" className="text-xl font-bold text-text">
        Report an incident
      </h2>
      <p className="mt-1 text-sm text-text-muted">
        Your report goes to an operator first. It does not create an alert.
      </p>

      {zonesError && (
        <div role="alert" className="feedback--error mt-4 text-sm font-medium">
          {zonesError}
        </div>
      )}

      {submitError && (
        <div role="alert" className="feedback--error mt-4 text-sm font-medium">
          {submitError}
        </div>
      )}

      {successMessage && (
        <div role="status" className="feedback--success mt-4 text-sm font-medium">
          {successMessage}
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-5">
        <div>
          <label htmlFor="incident-type" className="block text-sm font-semibold text-text">
            Incident type
          </label>
          <select
            id="incident-type"
            value={type}
            onChange={(e) => setType(e.target.value)}
            className="mt-1.5 h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
          >
            {INCIDENT_TYPES.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="incident-zone" className="block text-sm font-semibold text-text">
            Zone
          </label>
          {zoneLocked ? (
            <p
              id="incident-zone"
              aria-readonly="true"
              className="mt-1.5 flex h-11 items-center rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
            >
              {lockedZoneName}
            </p>
          ) : (
            <select
              id="incident-zone"
              value={zoneId}
              disabled={zonesLoading}
              aria-describedby={fieldErrors.zone_id ? 'zone-error' : undefined}
              onChange={(e) => setZoneId(e.target.value)}
              className="mt-1.5 h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
            >
              {zones.length === 0 && <option value="">Select a zone</option>}
              {zones.map((zone) => (
                <option key={zone.id} value={String(zone.id)}>
                  {zone.name}
                </option>
              ))}
            </select>
          )}
          {fieldErrors.zone_id && (
            <p id="zone-error" role="alert" className="mt-1.5 text-sm text-[#FCA5A5]">
              {fieldErrors.zone_id}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="location-detail" className="block text-sm font-semibold text-text">
            Location detail
          </label>
          <input
            id="location-detail"
            type="text"
            value={locationDetail}
            maxLength={LOCATION_MAX}
            aria-describedby={
              fieldErrors.location_detail
                ? 'location-detail-counter location-detail-error'
                : 'location-detail-counter'
            }
            onChange={(e) => setLocationDetail(e.target.value)}
            className="mt-1.5 h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-base text-text"
          />
          <p
            id="location-detail-counter"
            className="mt-1 text-xs font-semibold"
            style={{ color: counterColor(locationDetail.length, LOCATION_MAX) }}
            aria-label={`${locationDetail.length} of ${LOCATION_MAX} characters used`}
          >
            {locationDetail.length} / {LOCATION_MAX} characters
          </p>
          {fieldErrors.location_detail && (
            <p id="location-detail-error" role="alert" className="mt-1 text-sm text-[#FCA5A5]">
              {fieldErrors.location_detail}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="incident-description" className="block text-sm font-semibold text-text">
            Description
          </label>
          <textarea
            id="incident-description"
            rows={4}
            value={description}
            maxLength={DESCRIPTION_MAX}
            aria-describedby={
              fieldErrors.description
                ? 'description-counter description-error'
                : 'description-counter'
            }
            onChange={(e) => setDescription(e.target.value)}
            className="mt-1.5 min-h-[96px] w-full rounded-[6px] border border-line bg-surface-raised p-3 text-base text-text"
          />
          <p
            id="description-counter"
            className="mt-1 text-xs font-semibold"
            style={{ color: counterColor(description.length, DESCRIPTION_MAX) }}
            aria-label={`${description.length} of ${DESCRIPTION_MAX} characters used`}
          >
            {description.length} / {DESCRIPTION_MAX} characters
          </p>
          {fieldErrors.description && (
            <p id="description-error" role="alert" className="mt-1 text-sm text-[#FCA5A5]">
              {fieldErrors.description}
            </p>
          )}
        </div>

        <fieldset>
          <legend className="block text-sm font-semibold text-text">Suggested severity</legend>
          <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4" role="radiogroup">
            {SEVERITIES.map((item) => {
              const selected = suggestedSeverity === item.value
              return (
                <button
                  key={item.value}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => setSuggestedSeverity(item.value)}
                  className={`min-h-[44px] rounded-[6px] border px-3 py-2 text-xs font-semibold uppercase tracking-wide ${
                    selected
                      ? 'border-text bg-surface-raised text-text'
                      : 'border-line bg-surface text-text-muted'
                  }`}
                >
                  {item.label}
                </button>
              )
            })}
          </div>
        </fieldset>

        <button
          type="submit"
          disabled={submitting}
          aria-busy={submitting || undefined}
          className="btn btn--primary w-full text-base"
        >
          {submitting ? 'Sending…' : 'Submit report'}
        </button>
      </form>
    </section>
  )
}
