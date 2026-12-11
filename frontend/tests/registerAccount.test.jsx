import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import RegisterAccount from '../src/components/RegisterAccount.jsx'

describe('RegisterAccount', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('allows staff to register a student account without role selector', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          id: 10,
          name: 'Priya Student',
          email: 'priya@campusguard.local',
          role: 'student',
          zone_id: 1,
        }),
        { status: 201, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(
      <RegisterAccount
        token="staff-token"
        user={{ id: 2, role: 'staff', zone_id: 1 }}
        zones={[{ id: 1, name: 'Hostel A' }]}
        users={[]}
      />,
    )

    expect(screen.queryByLabelText('Role')).not.toBeInTheDocument()
    await user.type(screen.getByLabelText('Full name'), 'Priya Student')
    await user.type(screen.getByLabelText('Email'), 'priya@campusguard.local')
    await user.type(screen.getByLabelText('Password (minimum 8 characters)'), 'password123')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(
        'Account created for Priya Student (student).',
      )
    })
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/users',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          name: 'Priya Student',
          email: 'priya@campusguard.local',
          password: 'password123',
          role: 'student',
          zone_id: 1,
        }),
      }),
    )
  })

  it('allows operator to assign a staff member as operator', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          id: 2,
          name: 'Demo Staff',
          email: 'staff@campusguard.local',
          role: 'operator',
          zone_id: null,
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(
      <RegisterAccount
        token="op-token"
        user={{ id: 3, role: 'operator', zone_id: null }}
        zones={[{ id: 1, name: 'Hostel A' }]}
        users={[
          {
            id: 2,
            name: 'Demo Staff',
            email: 'staff@campusguard.local',
            role: 'staff',
            zone_id: 1,
          },
        ]}
      />,
    )

    await user.click(screen.getByRole('button', { name: 'Assign as operator' }))
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Updated Demo Staff to operator.')
    })
  })

  it('allows operator to update a student role to staff', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          id: 5,
          name: 'Asha Student',
          email: 'asha@campusguard.local',
          role: 'staff',
          zone_id: 1,
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    render(
      <RegisterAccount
        token="op-token"
        user={{ id: 3, role: 'operator', zone_id: null }}
        zones={[{ id: 1, name: 'Hostel A' }]}
        users={[
          {
            id: 5,
            name: 'Asha Student',
            email: 'asha@campusguard.local',
            role: 'student',
            zone_id: 1,
          },
        ]}
      />,
    )

    await user.click(screen.getByRole('button', { name: 'Set as staff' }))
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Updated Asha Student to staff.')
    })
  })
})
