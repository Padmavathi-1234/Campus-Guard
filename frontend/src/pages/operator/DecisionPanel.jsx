import { useEffect, useState } from 'react'
import { decideIncident } from '../../api/client.js'
import { markIncidentDuplicate } from '../../api/endpoints.js'

const NOTE_MAX_LENGTH = 500
const STATUS_LABELS = {
  pending: 'PENDING',
  approved: 'APPROVED',
  rejected: 'REJECTED',
  duplicate: 'DUPLICATE',
}

export default function DecisionPanel({
  incident,
  token,
  onDecided,
  duplicateCandidates = [],
}) {
  const [note, setNote] = useState('')
  const [duplicateOfId, setDuplicateOfId] = useState('')
  const [statusMessage, setStatusMessage] = useState('')
  const [error, setError] = useState('')
  const [pendingAction, setPendingAction] = useState(null)

  useEffect(() => {
    setNote('')
    setDuplicateOfId('')
    setStatusMessage('')
    setError('')
    setPendingAction(null)
  }, [incident?.id])

  if (!incident) {
    return (
      <section className="card border-dashed text-center" aria-label="Decision panel">
        <p className="text-base text-text">No report selected.</p>
        <p className="mt-1 text-sm text-text-muted">
          Choose a report from the verification queue to review it.
        </p>
      </section>
    )
  }

  const isPending = incident.status === 'pending'
  const isBusy = pendingAction !== null
  const noteLength = note.length
  const counterColor =
    noteLength >= NOTE_MAX_LENGTH
      ? 'text-[#FCA5A5]'
      : noteLength >= Math.floor(NOTE_MAX_LENGTH * 0.9)
        ? 'text-[#FDBA74]'
        : 'text-text-muted'

  const sameZoneCandidates = duplicateCandidates.filter(
    (candidate) =>
      candidate.id !== incident.id &&
      candidate.zone_id === incident.zone_id &&
      (candidate.status === 'pending' || candidate.status === 'approved'),
  )
  const selectedDuplicateId =
    duplicateOfId || (sameZoneCandidates[0] ? String(sameZoneCandidates[0].id) : '')

  async function submitDecision(decision) {
    if (!isPending || isBusy) return
    setError('')
    setStatusMessage('')
    setPendingAction(decision)
    try {
      const updated = await decideIncident(
        incident.id,
        { decision, note: note.trim() },
        token,
      )
      setStatusMessage(
        decision === 'approved' ? 'Report approved.' : 'Report rejected.',
      )
      if (onDecided) {
        onDecided(updated)
      }
    } catch (err) {
      setError(err?.message || 'Could not record the decision.')
    } finally {
      setPendingAction(null)
    }
  }

  async function submitDuplicate() {
    if (!isPending || isBusy || !selectedDuplicateId) return
    setError('')
    setStatusMessage('')
    setPendingAction('duplicate')
    try {
      const updated = await markIncidentDuplicate(
        incident.id,
        { duplicate_of_id: Number(selectedDuplicateId), note: note.trim() },
        token,
      )
      setStatusMessage('Report marked as duplicate.')
      if (onDecided) {
        onDecided(updated)
      }
    } catch (err) {
      setError(err?.message || 'Could not mark report as duplicate.')
    } finally {
      setPendingAction(null)
    }
  }

  return (
    <section className="card space-y-4" aria-labelledby="decision-panel-heading">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="decision-panel-heading" className="text-[22px] font-bold leading-[1.25]">
          Verification decision
        </h2>
        <span className="rounded-full border border-line px-3 py-1 text-xs font-semibold uppercase">
          {STATUS_LABELS[incident.status] ?? String(incident.status).toUpperCase()}
        </span>
      </div>

      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        <div>
          <dt className="text-text-muted">Type</dt>
          <dd className="font-semibold uppercase text-text">{incident.type}</dd>
        </div>
        <div>
          <dt className="text-text-muted">Suggested severity</dt>
          <dd className="font-semibold uppercase text-text">
            {incident.suggested_severity}
          </dd>
        </div>
        <div>
          <dt className="text-text-muted">Zone</dt>
          <dd className="text-text">
            {incident.zone_name ?? `Zone ${incident.zone_id}`}
          </dd>
        </div>
        {incident.reporter_name && (
          <div>
            <dt className="text-text-muted">Reporter</dt>
            <dd className="text-text">
              {incident.reporter_name}
              {incident.reporter_role ? ` (${incident.reporter_role})` : ''}
            </dd>
          </div>
        )}
        {incident.location_detail && (
          <div className="sm:col-span-2">
            <dt className="text-text-muted">Location detail</dt>
            <dd className="text-text">{incident.location_detail}</dd>
          </div>
        )}
        {incident.description && (
          <div className="sm:col-span-2">
            <dt className="text-text-muted">Description</dt>
            <dd className="text-base text-text">{incident.description}</dd>
          </div>
        )}
      </dl>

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

      <div>
        <label htmlFor="decision-note" className="block text-sm font-medium text-text">
          Decision note (optional)
        </label>
        <textarea
          id="decision-note"
          name="note"
          rows={3}
          maxLength={NOTE_MAX_LENGTH}
          value={note}
          disabled={!isPending || isBusy}
          onChange={(event) => setNote(event.target.value.slice(0, NOTE_MAX_LENGTH))}
          aria-describedby="decision-note-counter"
          className="mt-2 block min-h-[96px] w-full rounded-[6px] border border-line bg-surface-raised p-3 text-base text-text disabled:opacity-40"
        />
        <p
          id="decision-note-counter"
          aria-label={`${noteLength} of ${NOTE_MAX_LENGTH} characters used`}
          className={`mt-1 text-sm ${counterColor}`}
        >
          {noteLength} / {NOTE_MAX_LENGTH} characters
        </p>
      </div>

      {!isPending && (
        <p className="text-sm text-text-muted">
          Only pending reports can be approved or rejected.
        </p>
      )}

      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          disabled={!isPending || isBusy}
          aria-busy={pendingAction === 'approved' || undefined}
          onClick={() => submitDecision('approved')}
          className="btn btn--primary text-base"
        >
          {pendingAction === 'approved' ? 'Saving…' : 'Approve report'}
        </button>
        <button
          type="button"
          disabled={!isPending || isBusy}
          aria-busy={pendingAction === 'rejected' || undefined}
          onClick={() => submitDecision('rejected')}
          className="btn btn--destructive text-base"
        >
          {pendingAction === 'rejected' ? 'Saving…' : 'Reject report'}
        </button>
      </div>

      {isPending && sameZoneCandidates.length > 0 && (
        <div className="space-y-3 border-t border-line pt-4">
          <div>
            <label
              htmlFor="duplicate-parent-select"
              className="block text-sm font-medium text-text"
            >
              Mark as duplicate of
            </label>
            <select
              id="duplicate-parent-select"
              value={selectedDuplicateId}
              disabled={isBusy}
              onChange={(event) => setDuplicateOfId(event.target.value)}
              className="mt-2 block h-11 w-full rounded-[6px] border border-line bg-surface-raised px-3 text-sm text-text"
            >
              {sameZoneCandidates.map((candidate) => (
                <option key={candidate.id} value={String(candidate.id)}>
                  #{candidate.id} — {candidate.type} ({candidate.location_detail})
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            disabled={isBusy || !selectedDuplicateId}
            aria-busy={pendingAction === 'duplicate' || undefined}
            onClick={submitDuplicate}
            className="btn btn--secondary text-sm"
          >
            {pendingAction === 'duplicate' ? 'Saving…' : 'Mark as duplicate'}
          </button>
        </div>
      )}
    </section>
  )
}
