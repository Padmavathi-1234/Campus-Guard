import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ActiveAlerts from '../src/pages/student/ActiveAlerts.jsx'

function sampleAlerts() {
  return [
    {
      id: 10,
      incident_id: 2,
      type: 'power',
      severity: 'low',
      instructions: 'Use stairs in Library block.',
      zone_id: 2,
      zone_name: 'Library',
      status: 'active',
      created_at: '2026-12-11T09:00:00Z',
      acknowledged: false,
      acknowledged_at: null,
    },
    {
      id: 11,
      incident_id: 3,
      type: 'fire',
      severity: 'critical',
      instructions: 'Leave Hostel A immediately via east exit.',
      zone_id: null,
      zone_name: null,
      status: 'active',
      created_at: '2026-12-11T08:00:00Z',
      acknowledged: false,
      acknowledged_at: null,
    },
  ]
}

describe('ActiveAlerts and Acknowledge button', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('sorts by severity then newest, shows scope line, and hides reporter/counts', () => {
    render(<ActiveAlerts token="student-token" alerts={sampleAlerts()} />)

    expect(
      screen.getByText('Shown in this app to people in your zone and to campus-wide alerts.'),
    ).toBeInTheDocument()

    const headings = screen.getAllByRole('heading', { level: 3 })
    expect(headings.map((el) => el.textContent.toLowerCase())).toEqual(['fire', 'power'])
    expect(screen.getByText('Campus-wide')).toBeInTheDocument()
    expect(screen.getByText('Library')).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('CRITICAL')
    expect(screen.queryByText(/reported by/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/acknowledgement count/i)).not.toBeInTheDocument()
  })

  it('renders empty state when there are no active alerts', () => {
    render(<ActiveAlerts token="student-token" alerts={[]} />)
    expect(
      screen.getByText('No active alerts for your zone right now.'),
    ).toBeInTheDocument()
  })

  it('transitions idle -> sending -> acknowledged and blocks duplicate taps', async () => {
    const user = userEvent.setup()
    let resolveFetch
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveFetch = resolve
        }),
    )

    render(<ActiveAlerts token="student-token" alerts={[sampleAlerts()[1]]} />)

    const button = screen.getByRole('button', { name: 'Acknowledge' })
    await user.click(button)
    await user.click(button)

    expect(fetchSpy).toHaveBeenCalledTimes(1)
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/alerts/11/acknowledge',
      expect.objectContaining({ method: 'POST' }),
    )
    expect(screen.getByRole('button', { name: 'Sending…' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Sending…' })).toHaveAttribute(
      'aria-busy',
      'true',
    )

    resolveFetch(
      new Response(
        JSON.stringify({
          id: 99,
          alert_id: 11,
          user_id: 1,
          created_at: '2026-12-11T09:05:00Z',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    await waitFor(() => {
      expect(screen.getByText(/Acknowledged/)).toBeInTheDocument()
    })
    expect(screen.queryByRole('button', { name: 'Acknowledge' })).not.toBeInTheDocument()
  })

  it('shows required 404 message and 409 API reason message', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ status: 404, code: 'not_found', message: 'Alert not found.' }),
          { status: 404, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            status: 409,
            code: 'conflict',
            message: 'Resolved alerts cannot be acknowledged.',
          }),
          { status: 409, headers: { 'Content-Type': 'application/json' } },
        ),
      )

    render(<ActiveAlerts token="student-token" alerts={sampleAlerts()} />)

    const buttons = screen.getAllByRole('button', { name: 'Acknowledge' })
    await user.click(buttons[0])

    expect(
      await screen.findByText('This alert is not available to you.'),
    ).toBeInTheDocument()

    await user.click(buttons[1])
    expect(
      await screen.findByText('Resolved alerts cannot be acknowledged.'),
    ).toBeInTheDocument()
    expect(fetchSpy).toHaveBeenCalledTimes(2)
  })
})
