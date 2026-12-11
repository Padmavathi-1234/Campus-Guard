import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { AuthProvider } from '../src/auth/AuthContext.jsx'
import RequireRole from '../src/auth/RequireRole.jsx'

const BANNED_TERMS = [
  'guarantee',
  'guaranteed',
  'ensure your safety',
  'prevent emergencies',
  'every person will receive',
  'reach everyone',
  'text message',
  'email notification',
  'push notification',
  'whatsapp',
  'emergency services have been contacted',
  'police notified',
  'ambulance on the way',
  'works offline',
  'amazon',
]

function collectSourceFiles(dir) {
  const entries = fs.readdirSync(dir, { withFileTypes: true })
  const files = []
  for (const entry of entries) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      files.push(...collectSourceFiles(full))
    } else if (entry.name.endsWith('.js') || entry.name.endsWith('.jsx')) {
      files.push(full)
    }
  }
  return files
}

describe('RequireRole guard', () => {
  it('blocks a student from operator-only content', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <RequireRole allowedRoles={['operator']} user={{ id: 1, role: 'student' }}>
            <h1>Operator Secret</h1>
          </RequireRole>
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.queryByRole('heading', { name: 'Operator Secret' })).not.toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Your account does not have permission to view this screen.',
    )
  })

  it('renders protected content for an allowed role', () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <RequireRole allowedRoles={['operator']} user={{ id: 2, role: 'operator' }}>
            <h1>Operator Console</h1>
          </RequireRole>
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.getByRole('heading', { name: 'Operator Console' })).toBeInTheDocument()
  })
})

describe('G10 UI copy check', () => {
  it('contains no banned terms in frontend/src', () => {
    const __dirname = path.dirname(fileURLToPath(import.meta.url))
    const srcDir = path.resolve(__dirname, '../src')
    const files = collectSourceFiles(srcDir)

    for (const file of files) {
      const content = fs.readFileSync(file, 'utf8').toLowerCase()
      for (const term of BANNED_TERMS) {
        expect(content, `Found banned term "${term}" in ${file}`).not.toContain(term)
      }
    }
  })
})

