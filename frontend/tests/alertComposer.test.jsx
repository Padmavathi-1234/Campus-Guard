import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import AlertComposer from '../src/pages/operator/AlertComposer.jsx'
import DecisionPanel from '../src/pages/operator/DecisionPanel.jsx'

function sampleIncident(status = 'pending') {
  return {
    id: 42,
    type: 'fire',
    zone_id: 1,
    zone_name: 'Hostel A',
    location_detail: 'Second floor east corridor',
    description: 'Smoke coming from electrical cupboard.',
    suggested_severity: 'high',
    status,
    reporter_name: 'Demo Student',
    reporter_role: 'student',
  }
}

describe('DecisionPanel', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('approves a pending report with an optional note and calls onDecided', async () => {
    const user = userEvent.setup()
    const onDecided = vi.fn()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ ...sampleIncident('approved') }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    render(
      <DecisionPanel
        incident={sampleIncident('pending')}
        token="op-token"
        onDecided={onDecided}
      />,
    )

    expect(screen.getByText('0 / 500 characters')).toBeInTheDocument()
    await user.type(screen.getByLabelText('Decision note (optional)'), 'Verified by guard')
    expect(screen.getByText('17 / 500 characters')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Approve report' }))

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Report approved.')
    })
    expect(onDecided).toHaveBeenCalledTimes(1)
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/incidents/42/decision',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ decision: 'approved', note: 'Verified by guard' }),
      }),
    )
  })

  it('rejects a pending report and shows API errors cleanly', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          status: 409,
          code: 'conflict',
          message: 'Incident already decided.',
        }),
        { status: 409, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(<DecisionPanel incident={sampleIncident('pending')} token="op-token" />)

    await user.click(screen.getByRole('button', { name: 'Reject report' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Incident already decided.',
    )
  })
})

describe('AlertComposer', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it.each(['pending', 'rejected'])(
    'is disabled for %s incidents and shows the required gate message',
    (status) => {
      render(<AlertComposer incident={sampleIncident(status)} token="op-token" />)

      expect(
        screen.getByText('Alerts can only be created from an approved report.'),
      ).toBeInTheDocument()
      expect(
        screen.getByRole('button', { name: 'Create in-app alert' }),
      ).toBeDisabled()
      expect(screen.getByLabelText('Instructions')).toBeDisabled()
    },
  )

  it('defaults scope to This zone, enables on approved incidents, and submits alert', async () => {
    const user = userEvent.setup()
    const onAlertCreated = vi.fn()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 7,
          incident_id: 42,
          type: 'fire',
          severity: 'critical',
          zone_id: null,
          status: 'active',
        }),
        { status: 201, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(
      <AlertComposer
        incident={sampleIncident('approved')}
        token="op-token"
        onAlertCreated={onAlertCreated}
      />,
    )

    const zoneRadio = screen.getByRole('radio', { name: /This zone/i })
    const campusRadio = screen.getByRole('radio', { name: 'Campus-wide' })
    expect(zoneRadio).toBeChecked()
    expect(campusRadio).not.toBeChecked()

    expect(
      screen.queryByText('Alerts can only be created from an approved report.'),
    ).not.toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Create in-app alert' }),
    ).toBeEnabled()

    await user.click(screen.getByRole('radio', { name: 'CRITICAL' }))
    await user.click(campusRadio)
    await user.type(
      screen.getByLabelText('Instructions'),
      'Leave the building by the stairs. Do not use lifts.',
    )

    await user.click(screen.getByRole('button', { name: 'Create in-app alert' }))

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('In-app alert created.')
    })
    expect(onAlertCreated).toHaveBeenCalledTimes(1)
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/alerts',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          incident_id: 42,
          severity: 'critical',
          instructions: 'Leave the building by the stairs. Do not use lifts.',
          campus_wide: true,
          zone_id: null,
        }),
      }),
    )
  })
})
