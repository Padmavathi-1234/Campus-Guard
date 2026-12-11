import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Queue from '../src/pages/operator/Queue.jsx'
import MyReports from '../src/pages/student/MyReports.jsx'
import ReportForm from '../src/pages/student/ReportForm.jsx'

const ZONES = [
  { id: 1, name: 'Hostel A' },
  { id: 2, name: 'Library' },
]

afterEach(() => {
  vi.restoreAllMocks()
})

describe('ReportForm', () => {
  it('validates required fields without calling the API', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi.spyOn(globalThis, 'fetch')

    render(<ReportForm token="jwt-token" zones={ZONES} />)

    await user.click(screen.getByRole('button', { name: 'Submit report' }))

    expect(screen.getByText('Enter a location detail.')).toBeInTheDocument()
    expect(screen.getByText('Describe what is happening.')).toBeInTheDocument()
    expect(fetchSpy).not.toHaveBeenCalled()
  })

  it('updates live length counters and submits a pending report', async () => {
    const user = userEvent.setup()
    const onSubmitted = vi.fn()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 42,
          type: 'fire',
          zone_id: 1,
          zone_name: 'Hostel A',
          location_detail: 'Room 204',
          description: 'Smoke near heater.',
          suggested_severity: 'high',
          status: 'pending',
          duplicate_of_id: null,
          created_at: '2026-12-11T10:00:00Z',
          updated_at: '2026-12-11T10:00:00Z',
        }),
        { status: 201, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(<ReportForm token="jwt-token" zones={ZONES} onSubmitted={onSubmitted} />)

    const locationInput = screen.getByLabelText('Location detail')
    const descriptionInput = screen.getByLabelText('Description')

    await user.type(locationInput, 'Room 204')
    await user.type(descriptionInput, 'Smoke near heater.')
    expect(screen.getByText('8 / 200 characters')).toBeInTheDocument()
    expect(screen.getByText('18 / 1000 characters')).toBeInTheDocument()

    await user.click(screen.getByRole('radio', { name: 'HIGH' }))
    await user.click(screen.getByRole('button', { name: 'Submit report' }))

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/pending/i)
    })

    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/incidents',
      expect.objectContaining({
        method: 'POST',
        headers: expect.objectContaining({
          Authorization: 'Bearer jwt-token',
          'Content-Type': 'application/json',
        }),
        body: JSON.stringify({
          type: 'fire',
          zone_id: 1,
          location_detail: 'Room 204',
          description: 'Smoke near heater.',
          suggested_severity: 'high',
        }),
      }),
    )
    expect(onSubmitted).toHaveBeenCalledTimes(1)
  })

  it('shows a visible error message when submission fails', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          status: 403,
          code: 'forbidden',
          message: 'You do not have permission to view another zone.',
        }),
        { status: 403, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(<ReportForm token="jwt-token" zones={ZONES} />)

    await user.type(screen.getByLabelText('Location detail'), 'Hallway')
    await user.type(screen.getByLabelText('Description'), 'Blocked exit.')
    await user.click(screen.getByRole('button', { name: 'Submit report' }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(
        'You do not have permission to view another zone.',
      )
    })
  })
})

describe('MyReports and Operator Queue', () => {
  it('renders empty states when there are no items', () => {
    render(<MyReports token="jwt-token" reports={[]} />)
    expect(screen.getByText('You have not submitted any reports yet.')).toBeInTheDocument()

    render(<Queue token="jwt-token" items={[]} />)
    expect(screen.getByText('No reports are waiting for review.')).toBeInTheDocument()
  })

  it('shows status text in MyReports without reporter identity, and reporter name in Queue', () => {
    const { unmount } = render(
      <MyReports
        token="jwt-token"
        reports={[
          {
            id: 7,
            type: 'medical',
            zone_id: 1,
            zone_name: 'Hostel A',
            location_detail: 'Lobby',
            description: 'Sprained ankle.',
            suggested_severity: 'low',
            status: 'pending',
            reporter_name: 'Student A',
            created_at: '2026-12-11T10:00:00Z',
          },
        ]}
      />,
    )
    expect(screen.getByText('PENDING')).toBeInTheDocument()
    expect(screen.getByText('Waiting for review by an operator.')).toBeInTheDocument()
    expect(screen.queryByText(/Student A/)).not.toBeInTheDocument()
    unmount()

    render(
      <Queue
        token="jwt-token"
        items={[
          {
            id: 7,
            type: 'medical',
            zone_id: 1,
            zone_name: 'Hostel A',
            location_detail: 'Lobby',
            description: 'Sprained ankle.',
            suggested_severity: 'low',
            status: 'pending',
            reporter_id: 3,
            reporter_name: 'Student A',
            reporter_role: 'student',
            created_at: '2026-12-11T10:00:00Z',
          },
        ]}
      />,
    )
    expect(screen.getByText(/Reported by Student A \(student\)/)).toBeInTheDocument()
  })
})
