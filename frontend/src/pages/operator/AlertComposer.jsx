import { useEffect, useRef, useState } from 'react'
import { createAlert } from '../../api/client.js'

const INSTRUCTIONS_MAX_LENGTH = 1000
const SEVERITY_OPTIONS = [
  { value: 'low', label: 'LOW' },
  { value: 'medium', label: 'MEDIUM' },
  { value: 'high', label: 'HIGH' },
  { value: 'critical', label: 'CRITICAL' },
]

export default function AlertComposer({ incident, token, onAlertCreated }) {
  const instructionsRef = useRef(null)
  const [severity, setSeverity] = useState(incident?.suggested_severity || 'medium')
  const [scope, setScope] = useState('zone')
  const [instructions, setInstructions] = useState('')
  const [statusMessage, setStatusMessage] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    setSeverity(incident?.suggested_severity || 'medium')
    setScope('zone')
    setInstructions('')
    setStatusMessage('')
    setError('')
    setIsSubmitting(false)
  }, [incident?.id, incident?.suggested_severity])

  const isApproved = incident?.status === 'approved'
  const canSubmit = isApproved && !isSubmitting
  const instructionsLength = instructions.length
  const counterColor =
    instructionsLength >= INSTRUCTIONS_MAX_LENGTH
      ? 'text-[#FCA5A5]'
      : instructionsLength >= Math.floor(INSTRUCTIONS_MAX_LENGTH * 0.9)
        ? 'text-[#FDBA74]'
        : 'text-text-muted'

  async function handleSubmit(event) {
    event.preventDefault()
    if (!canSubmit) return

    const trimmed = instructions.trim()
    if (!trimmed) {
      setError('Enter clear instructions for the in-app alert.')
      instructionsRef.current?.focus()
      return
    }

    setError('')
    setStatusMessage('')
    setIsSubmitting(true)
    try {
      const payload = {
        incident_id: incident.id,
        severity,
        instructions: trimmed,
        campus_wide: scope === 'campus',
        zone_id: scope === 'campus' ? null : incident.zone_id,
      }
      const created = await createAlert(payload, token)
      setStatusMessage('In-app alert created.')
      if (onAlertCreated) {
        onAlertCreated(created)
      }
    } catch (err) {
      setError(err?.message || 'Could not create the in-app alert.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className="card space-y-4" aria-labelledby="alert-composer-heading">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="alert-composer-heading" className="text-[22px] font-bold leading-[1.25]">
          Alert composer
        </h2>
        {incident?.type && (
          <span className="rounded-full border border-line px-3 py-1 text-xs font-semibold uppercase">
            Type: {incident.type}
          </span>
        )}
      </div>

      {!isApproved && (
        <p role="note" className="feedback--info text-sm font-medium">
          Alerts can only be created from an approved report.
        </p>
      )}

      {statusMessage && (
        <div role="status" className="feedback--success text-sm font-medium">
          {statusMessage}
        </div>
      )}

      {error && (
        <div role="alert" className="feedback--error text-sm font-medium">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <fieldset disabled={!isApproved || isSubmitting} className="space-y-4 disabled:opacity-60">
          <fieldset>
            <legend className="block text-sm font-medium text-text">Severity</legend>
            <div
              role="radiogroup"
              aria-label="Severity"
              className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4"
            >
              {SEVERITY_OPTIONS.map((option) => {
                const selected = severity === option.value
                return (
                  <button
                    key={option.value}
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    disabled={!isApproved || isSubmitting}
                    onClick={() => setSeverity(option.value)}
                    className={`min-h-[44px] rounded-[6px] border px-3 text-xs font-semibold uppercase ${
                      selected
                        ? 'border-text bg-surface-raised text-text'
                        : 'border-line bg-void text-text-muted'
                    }`}
                  >
                    {option.label}
                  </button>
                )
              })}
            </div>
          </fieldset>

          <fieldset className="space-y-2">
            <legend className="block text-sm font-medium text-text">Scope</legend>
            <div className="flex flex-wrap gap-4">
              <label className="flex min-h-[44px] items-center gap-2 text-base text-text">
                <input
                  type="radio"
                  name="alert-scope"
                  value="zone"
                  checked={scope === 'zone'}
                  disabled={!isApproved || isSubmitting}
                  onChange={() => setScope('zone')}
                />
                <span>
                  This zone
                  {incident?.zone_name ? ` (${incident.zone_name})` : ''}
                </span>
              </label>

              <label className="flex min-h-[44px] items-center gap-2 text-base text-text">
                <input
                  type="radio"
                  name="alert-scope"
                  value="campus"
                  checked={scope === 'campus'}
                  disabled={!isApproved || isSubmitting}
                  onChange={() => setScope('campus')}
                />
                <span>Campus-wide</span>
              </label>
            </div>
          </fieldset>

          <div>
            <label
              htmlFor="alert-instructions"
              className="block text-sm font-medium text-text"
            >
              Instructions
            </label>
            <textarea
              ref={instructionsRef}
              id="alert-instructions"
              name="instructions"
              rows={4}
              maxLength={INSTRUCTIONS_MAX_LENGTH}
              value={instructions}
              disabled={!isApproved || isSubmitting}
              onChange={(event) =>
                setInstructions(event.target.value.slice(0, INSTRUCTIONS_MAX_LENGTH))
              }
              aria-describedby="alert-instructions-counter"
              className="mt-2 block min-h-[96px] w-full rounded-[6px] border border-line bg-surface-raised p-3 text-base text-text disabled:opacity-40"
              required
            />
            <p
              id="alert-instructions-counter"
              aria-label={`${instructionsLength} of ${INSTRUCTIONS_MAX_LENGTH} characters used`}
              className={`mt-1 text-sm ${counterColor}`}
            >
              {instructionsLength} / {INSTRUCTIONS_MAX_LENGTH} characters
            </p>
          </div>
        </fieldset>

        <button
          type="submit"
          disabled={!canSubmit}
          aria-busy={isSubmitting || undefined}
          className="btn btn--primary w-full text-base sm:w-auto"
        >
          {isSubmitting ? 'Sending…' : 'Create in-app alert'}
        </button>
      </form>
    </section>
  )
}
