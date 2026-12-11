import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../src/auth/AuthContext.jsx'
import RequireRole from '../src/auth/RequireRole.jsx'
import DeliveryHealthBadge from '../src/components/DeliveryHealthBadge.jsx'
import DeadLetters from '../src/pages/operator/DeadLetters.jsx'

function sampleDeadLetters() {
  return [
    {
      id: 91,
      delivery_id: 301,
      alert_id: 12,
      alert_type: 'fire',
      user_id: 5,
      user_name: 'Demo Student',
      channel: 'in_app',
      attempt_count: 3,
      final_error: 'Simulated delivery timeout',
      created_at: '2026-12-11T09:10:00Z',
      redriven_at: null,
    },
  ]
}

describe('DeliveryHealthBadge', () => {
  it('renders delivered, retrying, and dead counts', () => {
    render(
      <DeliveryHealthBadge counts={{ delivered: 12, failed: 2, dead: 1, cancelled: 0 }} />,
    )

    expect(screen.getByText('Delivered: 12')).toBeInTheDocument()
    expect(screen.getByText('Retrying: 2')).toBeInTheDocument()
    expect(screen.getByText('Dead: 1')).toBeInTheDocument()
  })
})

describe('DeadLetters', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('shows loading state while fetching dead letters', () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise(() => {}))

    render(<DeadLetters token="op-token" />)
    expect(screen.getByRole('status')).toHaveTextContent('Loading…')
  })

  it('shows empty state when no dead letters exist', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    render(<DeadLetters token="op-token" />)
    expect(await screen.findByText('No open dead letters.')).toBeInTheDocument()
  })

  it('shows error banner when loading fails', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ code: 'forbidden', message: 'Operator role required.' }), {
        status: 403,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    render(<DeadLetters token="stu-token" />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Operator role required.')
  })

  it('confirms and redrives a dead letter', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ id: 91, redriven_at: '2026-12-11T09:15:00Z' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    render(<DeadLetters token="op-token" items={sampleDeadLetters()} />)

    expect(screen.getByText('Alert #12 (fire)')).toBeInTheDocument()
    expect(screen.getByText('Attempts: 3')).toBeInTheDocument()
    expect(screen.getByText(/Simulated delivery timeout/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Redrive' }))
    await user.click(screen.getByRole('button', { name: 'Confirm redrive' }))

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Delivery queued for redrive.')
    })
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/dead-letters/91/redrive',
      expect.objectContaining({ method: 'POST' }),
    )
  })

  it('shows 409 error banner when redriving a resolved alert', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({ code: 'conflict', message: 'Cannot redrive a resolved alert.' }),
        { status: 409, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(<DeadLetters token="op-token" items={sampleDeadLetters()} />)

    await user.click(screen.getByRole('button', { name: 'Redrive' }))
    await user.click(screen.getByRole('button', { name: 'Confirm redrive' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Cannot redrive a resolved alert.',
    )
  })

  it('blocks non-operator roles via RequireRole', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <RequireRole allowedRoles={['operator']} user={{ id: 4, role: 'staff' }}>
            <DeadLetters token="staff-token" items={sampleDeadLetters()} />
          </RequireRole>
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.queryByText('Alert #12 (fire)')).not.toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Your account does not have permission to view this screen.',
    )
  })
})
