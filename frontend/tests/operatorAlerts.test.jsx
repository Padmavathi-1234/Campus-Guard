import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ActiveAlertsOps from '../src/pages/operator/ActiveAlertsOps.jsx'
import ResponseView from '../src/pages/operator/ResponseView.jsx'

function sampleAlert(status = 'active') {
  return {
    id: 7,
    incident_id: 42,
    type: 'fire',
    severity: 'high',
    instructions: 'Evacuate Hostel A.',
    zone_id: 1,
    zone_name: 'Hostel A',
    status,
    created_by: 3,
    created_at: '2026-12-11T10:00:00Z',
    updated_at: '2026-12-11T10:00:00Z',
  }
}

describe('ActiveAlertsOps', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('posts an update with 500-char counter and resolves/reactivates an alert', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: 1,
            alert_id: 7,
            message: 'Fire brigade arrived.',
            created_by: 3,
            created_at: '2026-12-11T10:05:00Z',
          }),
          { status: 201, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify(sampleAlert('resolved')), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify(sampleAlert('active')), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )

    render(
      <ActiveAlertsOps
        token="op-token"
        user={{ id: 3, role: 'operator' }}
        alerts={[sampleAlert('active')]}
      />,
    )

    expect(screen.getByText('0 / 500 characters')).toBeInTheDocument()
    await user.type(screen.getByLabelText('Alert update'), 'Fire brigade arrived.')
    expect(screen.getByText('21 / 500 characters')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Post update' }))
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Update posted.')
    })

    await user.click(screen.getByRole('button', { name: 'Mark resolved' }))
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Alert marked resolved.')
    })
    expect(
      screen.getByRole('button', { name: 'Reactivate alert' }),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Reactivate alert' }))
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Alert reactivated.')
    })

    expect(fetchSpy).toHaveBeenCalledTimes(3)
    expect(fetchSpy).toHaveBeenNthCalledWith(
      1,
      '/api/alerts/7/updates',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ message: 'Fire brigade arrived.' }),
      }),
    )
    expect(fetchSpy).toHaveBeenNthCalledWith(
      2,
      '/api/alerts/7/status',
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({ status: 'resolved' }),
      }),
    )
  })

  it('blocks non-operator users from managing alerts', () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    render(
      <ActiveAlertsOps
        token="student-token"
        user={{ id: 1, role: 'student' }}
      />,
    )

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Only operators can manage alerts.',
    )
    expect(fetchSpy).not.toHaveBeenCalled()
  })
})

describe('ResponseView', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('shows in-app delivery counts, acknowledgement count, and updates', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          alert_id: 7,
          status: 'active',
          delivery_counts: {
            pending: 1,
            delivered: 4,
            failed: 1,
            dead: 0,
            cancelled: 0,
          },
          total_deliveries: 6,
          acknowledgement_count: 3,
          updates: [
            {
              id: 1,
              alert_id: 7,
              message: 'Checking floor 2.',
              created_by: 3,
              created_at: '2026-12-11T10:02:00Z',
            },
          ],
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(
      <ResponseView
        alertId={7}
        token="op-token"
        user={{ id: 3, role: 'operator' }}
      />,
    )

    expect(await screen.findByText('Checking floor 2.')).toBeInTheDocument()
    expect(
      screen.getByText('Delivery counts show in-app records only.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Acknowledgements')).toBeInTheDocument()
    expect(screen.getByText('3')).toBeInTheDocument()
    expect(screen.getByText('4')).toBeInTheDocument()
  })

  it('blocks student users from reaching the response view', () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch')
    render(
      <ResponseView
        alertId={7}
        token="student-token"
        user={{ id: 1, role: 'student' }}
      />,
    )

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Only operators can view response counts.',
    )
    expect(fetchSpy).not.toHaveBeenCalled()
  })
})
