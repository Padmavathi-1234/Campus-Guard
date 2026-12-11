import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { AppRoutes } from '../src/App.jsx'
import { AuthProvider, useAuth } from '../src/auth/AuthContext.jsx'

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={['/login']}>
      <AppRoutes />
    </MemoryRouter>,
  )
}

function AuthStatusHarness() {
  const { isAuthenticated, user, logout } = useAuth()
  return (
    <div>
      <span>{isAuthenticated ? `logged-in:${user.role}` : 'logged-out'}</span>
      <button type="button" onClick={logout}>
        Log out
      </button>
    </div>
  )
}

describe('LoginPage', () => {
  beforeEach(() => {
    window.sessionStorage.clear()
    window.localStorage.clear()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('renders labelled email and password fields and sign-in button', () => {
    renderLogin()

    expect(screen.getByLabelText('Email')).toBeInTheDocument()
    expect(screen.getByLabelText('Password')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeInTheDocument()
    expect(
      screen.getByText('Local demo build. Alerts appear in this app.'),
    ).toBeInTheDocument()
  })

  it('shows an error alert on 401 and stores nothing in sessionStorage', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          status: 401,
          code: 'unauthorized',
          message: 'Invalid email or password.',
        }),
        { status: 401, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    renderLogin()
    await user.type(screen.getByLabelText('Email'), 'student@campusguard.local')
    await user.type(screen.getByLabelText('Password'), 'wrong-password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Email or password is not correct.')
    expect(window.sessionStorage.getItem('campusguard.session')).toBeNull()
  })

  it('stores the token in sessionStorage and navigates to the role page on success', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          access_token: 'jwt-token-value',
          token_type: 'bearer',
          user: {
            id: 1,
            name: 'Demo Student',
            email: 'student@campusguard.local',
            role: 'student',
            zone_id: 1,
          },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    renderLogin()
    await user.type(screen.getByLabelText('Email'), 'student@campusguard.local')
    await user.type(screen.getByLabelText('Password'), 'valid-password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Student' })).toBeInTheDocument()
    })

    const stored = JSON.parse(window.sessionStorage.getItem('campusguard.session'))
    expect(stored.token).toBe('jwt-token-value')
    expect(stored.user.role).toBe('student')
    expect(window.localStorage.length).toBe(0)
  })

  it('clears sessionStorage on logout', async () => {
    const user = userEvent.setup()
    window.sessionStorage.setItem(
      'campusguard.session',
      JSON.stringify({
        token: 'jwt-token-value',
        user: { id: 1, name: 'Demo Student', role: 'student', zone_id: 1 },
      }),
    )

    render(
      <AuthProvider>
        <AuthStatusHarness />
      </AuthProvider>,
    )

    expect(screen.getByText('logged-in:student')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Log out' }))

    expect(screen.getByText('logged-out')).toBeInTheDocument()
    expect(window.sessionStorage.getItem('campusguard.session')).toBeNull()
    expect(window.localStorage.length).toBe(0)
  })

  it('shows the network error message when the backend cannot be reached', async () => {
    const user = userEvent.setup()
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))

    renderLogin()
    await user.type(screen.getByLabelText('Email'), 'student@campusguard.local')
    await user.type(screen.getByLabelText('Password'), 'valid-password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(
      'Could not reach the app server. Check that the local backend is running.',
    )
  })

  it('registers a new student from the login page and signs in as student', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(JSON.stringify([{ id: 1, name: 'Hostel A' }]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            access_token: 'student-reg-token',
            token_type: 'bearer',
            user: {
              id: 12,
              name: 'Asha Student',
              email: 'asha@campusguard.local',
              role: 'student',
              zone_id: 1,
            },
          }),
          { status: 201, headers: { 'Content-Type': 'application/json' } },
        ),
      )

    renderLogin()
    await user.click(screen.getByRole('button', { name: 'Register' }))

    expect(await screen.findByRole('option', { name: 'Hostel A' })).toBeInTheDocument()
    await user.type(screen.getByLabelText('Full name'), 'Asha Student')
    await user.type(screen.getByLabelText('Email'), 'asha@campusguard.local')
    await user.type(screen.getByLabelText('Password (minimum 8 characters)'), 'password123')
    await user.click(screen.getByRole('button', { name: 'Create student account' }))

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Student' })).toBeInTheDocument()
    })

    const stored = JSON.parse(window.sessionStorage.getItem('campusguard.session'))
    expect(stored.token).toBe('student-reg-token')
    expect(stored.user.role).toBe('student')
    expect(fetchSpy).toHaveBeenNthCalledWith(
      2,
      '/api/auth/register',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          name: 'Asha Student',
          email: 'asha@campusguard.local',
          password: 'password123',
          zone_id: 1,
        }),
      }),
    )
  })
})
