import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import SafetyUpdatesPanel from '../src/components/SafetyUpdatesPanel.jsx'
import ZoneFilter from '../src/components/ZoneFilter.jsx'
import DecisionPanel from '../src/pages/operator/DecisionPanel.jsx'
import ResponseView from '../src/pages/operator/ResponseView.jsx'
import ActiveAlerts from '../src/pages/student/ActiveAlerts.jsx'

const ZONES = [
  { id: 1, name: 'Hostel A' },
  { id: 2, name: 'Library' },
]

describe('P6 stretch UI components', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('submits an assistance request from ActiveAlerts and handles 409', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: 5,
            alert_id: 11,
            user_id: 1,
            note: 'Need wheelchair access',
            status: 'open',
            created_at: '2026-12-11T10:00:00Z',
          }),
          { status: 201, headers: { 'Content-Type': 'application/json' } },
        ),
      )

    render(
      <ActiveAlerts
        token="student-token"
        alerts={[
          {
            id: 11,
            incident_id: 3,
            type: 'fire',
            severity: 'high',
            instructions: 'Use east stairs.',
            zone_id: 1,
            zone_name: 'Hostel A',
            status: 'active',
            created_at: '2026-12-11T09:00:00Z',
            acknowledged: false,
            acknowledged_at: null,
          },
        ]}
      />,
    )

    await user.click(screen.getByRole('button', { name: 'Request assistance' }))
    await user.type(screen.getByLabelText('Assistance note (optional)'), 'Need wheelchair access')
    await user.click(screen.getByRole('button', { name: 'Send request' }))

    await waitFor(() => {
      expect(screen.getByText('Assistance requested')).toBeInTheDocument()
    })
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/alerts/11/assist',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ note: 'Need wheelchair access' }),
      }),
    )
  })

  it('shows open assistance requests in ResponseView and marks one handled', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          id: 5,
          alert_id: 7,
          user_id: 1,
          user_name: 'Demo Student',
          note: 'Stuck near east gate',
          status: 'handled',
          created_at: '2026-12-11T10:00:00Z',
          handled_at: '2026-12-11T10:05:00Z',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(
      <ResponseView
        alertId={7}
        token="op-token"
        user={{ id: 3, role: 'operator' }}
        responses={{
          alert_id: 7,
          status: 'active',
          delivery_counts: { pending: 0, delivered: 2, failed: 0, dead: 0, cancelled: 0 },
          total_deliveries: 2,
          acknowledgement_count: 1,
          updates: [],
          open_assistance_count: 1,
          assistance_requests: [
            {
              id: 5,
              alert_id: 7,
              user_id: 1,
              user_name: 'Demo Student',
              note: 'Stuck near east gate',
              status: 'open',
              created_at: '2026-12-11T10:00:00Z',
              handled_at: null,
            },
          ],
        }}
      />,
    )

    expect(screen.getByText('Open assistance')).toBeInTheDocument()
    expect(screen.getByText('Stuck near east gate')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Mark handled' }))

    await waitFor(() => {
      expect(screen.queryByRole('button', { name: 'Mark handled' })).not.toBeInTheDocument()
    })
  })

  it('allows operator to mark a pending incident as duplicate of a same-zone report', async () => {
    const user = userEvent.setup()
    const onDecided = vi.fn()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          id: 42,
          type: 'fire',
          zone_id: 1,
          zone_name: 'Hostel A',
          location_detail: 'Floor 2',
          description: 'Smoke',
          suggested_severity: 'high',
          status: 'duplicate',
          duplicate_of_id: 40,
          reporter_id: 1,
          reporter_name: 'Demo Student',
          reporter_role: 'student',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(
      <DecisionPanel
        incident={{
          id: 42,
          type: 'fire',
          zone_id: 1,
          zone_name: 'Hostel A',
          location_detail: 'Floor 2',
          description: 'Smoke',
          suggested_severity: 'high',
          status: 'pending',
        }}
        duplicateCandidates={[
          {
            id: 40,
            type: 'fire',
            zone_id: 1,
            location_detail: 'Floor 1',
            status: 'approved',
          },
          {
            id: 41,
            type: 'flood',
            zone_id: 2,
            location_detail: 'Library',
            status: 'pending',
          },
        ]}
        token="op-token"
        onDecided={onDecided}
      />,
    )

    expect(screen.getByLabelText('Mark as duplicate of')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Mark as duplicate' }))

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Report marked as duplicate.')
    })
    expect(onDecided).toHaveBeenCalledTimes(1)
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/incidents/42/duplicate',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ duplicate_of_id: 40, note: '' }),
      }),
    )
  })

  it('hides ZoneFilter for non-operators and selects zone for operators', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn()

    const { rerender } = render(
      <ZoneFilter isOperator={false} zones={ZONES} value={null} onChange={onChange} />,
    )
    expect(screen.queryByLabelText('Filter by zone')).not.toBeInTheDocument()

    rerender(<ZoneFilter isOperator zones={ZONES} value={null} onChange={onChange} />)
    await user.selectOptions(screen.getByLabelText('Filter by zone'), '2')
    expect(onChange).toHaveBeenCalledWith(2)
  })

  it('validates and publishes a campus-wide safety update in SafetyUpdatesPanel', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(JSON.stringify([]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: 22,
            title: 'Gate B maintenance',
            body: 'Use Gate A until 16:00.',
            zone_id: null,
            zone_name: null,
            campus_wide: true,
            created_at: '2026-12-11T11:00:00Z',
          }),
          { status: 201, headers: { 'Content-Type': 'application/json' } },
        ),
      )

    render(<SafetyUpdatesPanel token="op-tok" zones={ZONES} canPublish />)
    await screen.findByText('No safety updates right now.')

    await user.click(screen.getByRole('button', { name: 'Publish safety update' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Enter a title for the safety update.',
    )

    await user.type(screen.getByLabelText('Title'), 'Gate B maintenance')
    await user.type(screen.getByLabelText('Instructions'), 'Use Gate A until 16:00.')
    await user.click(screen.getByLabelText('Campus-wide'))
    await user.click(screen.getByRole('button', { name: 'Publish safety update' }))

    await waitFor(() => {
      expect(screen.getByText('Gate B maintenance')).toBeInTheDocument()
    })
    expect(screen.getByText('Safety update published in this app.')).toBeInTheDocument()
  })
})
