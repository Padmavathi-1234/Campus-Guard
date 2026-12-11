import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import AuditView from '../src/pages/operator/AuditView.jsx'

describe('AuditView', () => {
  it('renders empty state when no records match', () => {
    render(<AuditView token="op-token" items={[]} />)
    expect(screen.getByText('No audit records match these filters.')).toBeInTheDocument()
  })

  it('renders audit log rows in table', () => {
    render(
      <AuditView
        token="op-token"
        items={[
          {
            id: 1,
            actor_id: 2,
            actor_name: 'Operator One',
            action: 'alert.create',
            entity: 'alert',
            entity_id: 12,
            created_at: '2026-12-11T09:00:00Z',
          },
        ]}
      />,
    )

    expect(screen.getByText('Operator One')).toBeInTheDocument()
    expect(screen.getByText('alert.create')).toBeInTheDocument()
    expect(screen.getByText('alert')).toBeInTheDocument()
    expect(screen.getByText('12')).toBeInTheDocument()
  })
})
