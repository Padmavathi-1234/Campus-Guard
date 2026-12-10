import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { AppRoutes } from '../src/App.jsx'

function renderAt(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes />
    </MemoryRouter>,
  )
}

describe('route shells', () => {
  it('renders the login route', () => {
    renderAt('/login')
    expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument()
  })

  it('renders the three role shells', () => {
    renderAt('/student')
    expect(screen.getByRole('heading', { name: 'Student' })).toBeInTheDocument()
    renderAt('/staff')
    expect(screen.getByRole('heading', { name: 'Staff' })).toBeInTheDocument()
    renderAt('/operator')
    expect(screen.getByRole('heading', { name: 'Operator' })).toBeInTheDocument()
  })
})
