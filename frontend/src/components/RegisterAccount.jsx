import { useCallback, useEffect, useState } from 'react'
import { getZones } from '../api/client.js'
import { createUser, getUsers, updateUserRole } from '../api/endpoints.js'
import EmptyState from './EmptyState.jsx'
import ErrorBanner from './ErrorBanner.jsx'

export default function RegisterAccount({
  token,
  user,
  zones: providedZones = null,
  users: providedUsers = null,
}) {
  const isOperator = String(user?.role || '').toLowerCase() === 'operator'
  const isStaff = String(user?.role || '').toLowerCase() === 'staff'

  const [zones, setZones] = useState(providedZones ?? [])
  const [usersList, setUsersList] = useState(providedUsers ?? [])
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('student')
  const [zoneId, setZoneId] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [loadingUsers, setLoadingUsers] = useState(false)
  const [roleBusyId, setRoleBusyId] = useState(null)

  const loadDirectory = useCallback(() => {
    if (!token || providedUsers !== null) return
    setLoadingUsers(true)
    getUsers(token)
      .then((list) => setUsersList(Array.isArray(list) ? list : []))
      .catch(() => {})
      .finally(() => setLoadingUsers(false))
  }, [providedUsers, token])

  useEffect(() => {
    if (!token) return
    if (providedZones === null) {
      getZones(token)
        .then((list) => {
          const items = Array.isArray(list) ? list : []
          setZones(items)
          if (items.length > 0 && !zoneId) {
            setZoneId(String(user?.zone_id ?? items[0].id))
          }
        })
        .catch(() => {})
    } else if (providedZones.length > 0 && !zoneId) {
      setZoneId(String(user?.zone_id ?? providedZones[0].id))
    }
    loadDirectory()
  }, [token, providedZones, user?.zone_id, zoneId, loadDirectory])

  if (!isOperator && !isStaff) {
    return (
      <ErrorBanner message="Only staff and operators can register accounts." />
    )
  }

  const effectiveRole = isStaff ? 'student' : role
  const needsZone = effectiveRole === 'student' || effectiveRole === 'staff'

  async function handleSubmit(event) {
    event.preventDefault()
    if (!token) return
    setSubmitting(true)
    setError('')
    setSuccess('')

    try {
      const created = await createUser(
        {
          name: name.trim(),
          email: email.trim(),
          password,
          role: effectiveRole,
          zone_id: needsZone && zoneId ? Number(zoneId) : null,
        },
        token,
      )
      setName('')
      setEmail('')
      setPassword('')
      setSuccess(`Account created for ${created.name} (${created.role}).`)
      setUsersList((prev) => [...prev, created])
    } catch (err) {
      setError(err?.message || 'Could not create account.')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRoleChange(targetUser, nextRole) {
    if (!token || !isOperator) return
    setRoleBusyId(targetUser.id)
    setError('')
    setSuccess('')
    try {
      const updated = await updateUserRole(
        targetUser.id,
        {
          role: nextRole,
          zone_id: nextRole === 'operator' ? null : targetUser.zone_id ?? (zones[0]?.id ?? null),
        },
        token,
      )
      setUsersList((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      )
      setSuccess(`Updated ${updated.name} to ${updated.role}.`)
    } catch (err) {
      setError(err?.message || 'Could not update role.')
    } finally {
      setRoleBusyId(null)
    }
  }

  return (
    <div className="space-y-6">
      <section className="card space-y-4" aria-labelledby="register-account-title">
        <div>
          <h2 id="register-account-title" className="text-xl font-bold text-text">
            Register account
          </h2>
          <p className="text-sm text-text-muted">
            {isStaff
              ? 'Staff members can register new student accounts.'
              : 'Operators can create student, staff, or operator accounts.'}
          </p>
        </div>

        <ErrorBanner message={error} />
        {success && (
          <p role="status" className="feedback--success text-sm">
            {success}
          </p>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1">
            <label htmlFor="reg-name" className="block text-sm font-medium text-text">
              Full name
            </label>
            <input
              id="reg-name"
              type="text"
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
              className="h-11 w-full rounded-md border border-line bg-surface-raised px-3 text-base text-text"
            />
          </div>

          <div className="space-y-1">
            <label htmlFor="reg-email" className="block text-sm font-medium text-text">
              Email
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="h-11 w-full rounded-md border border-line bg-surface-raised px-3 text-base text-text"
            />
          </div>

          <div className="space-y-1">
            <label htmlFor="reg-password" className="block text-sm font-medium text-text">
              Password (minimum 8 characters)
            </label>
            <input
              id="reg-password"
              type="password"
              required
              minLength={8}
              maxLength={72}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="h-11 w-full rounded-md border border-line bg-surface-raised px-3 text-base text-text"
            />
          </div>

          {isOperator ? (
            <div className="space-y-1">
              <label htmlFor="reg-role" className="block text-sm font-medium text-text">
                Role
              </label>
              <select
                id="reg-role"
                value={role}
                onChange={(event) => setRole(event.target.value)}
                className="h-11 w-full rounded-md border border-line bg-surface-raised px-3 text-base text-text"
              >
                <option value="student">Student</option>
                <option value="staff">Staff</option>
                <option value="operator">Operator</option>
              </select>
            </div>
          ) : (
            <p className="text-sm text-text-muted">
              Role: <strong className="text-text">Student</strong>
            </p>
          )}

          {needsZone && (
            <div className="space-y-1">
              <label htmlFor="reg-zone" className="block text-sm font-medium text-text">
                Zone
              </label>
              <select
                id="reg-zone"
                required
                value={zoneId}
                onChange={(event) => setZoneId(event.target.value)}
                className="h-11 w-full rounded-md border border-line bg-surface-raised px-3 text-base text-text"
              >
                <option value="">Select a zone</option>
                {zones.map((z) => (
                  <option key={z.id} value={z.id}>
                    {z.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            aria-busy={submitting ? 'true' : undefined}
            className="btn btn--primary text-sm"
          >
            {submitting ? 'Saving…' : 'Create account'}
          </button>
        </form>
      </section>

      {isOperator && (
        <section className="card space-y-4" aria-labelledby="manage-roles-title">
          <div>
            <h3 id="manage-roles-title" className="text-lg font-bold text-text">
              Manage staff and user roles
            </h3>
            <p className="text-sm text-text-muted">
              Assign a staff member as an operator or adjust user roles.
            </p>
          </div>

          {loadingUsers && (
            <p role="status" className="text-sm text-text-muted">
              Loading…
            </p>
          )}

          {!loadingUsers && usersList.length === 0 && (
            <EmptyState title="No user accounts found." />
          )}

          {!loadingUsers && usersList.length > 0 && (
            <ul className="space-y-2">
              {usersList.map((u) => {
                const isSelf = user?.id === u.id
                const isBusy = roleBusyId === u.id
                return (
                  <li
                    key={u.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-line bg-surface-raised p-3"
                  >
                    <div>
                      <p className="text-sm font-semibold text-text">
                        {u.name}{' '}
                        <span className="text-xs font-normal uppercase text-text-muted">
                          ({u.role})
                        </span>
                      </p>
                      <p className="text-xs text-text-muted">{u.email}</p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {u.role === 'student' && (
                        <>
                          <button
                            type="button"
                            disabled={isBusy || isSelf}
                            onClick={() => handleRoleChange(u, 'staff')}
                            className="btn btn--secondary text-xs"
                          >
                            {isBusy ? 'Saving…' : 'Set as staff'}
                          </button>
                          <button
                            type="button"
                            disabled={isBusy || isSelf}
                            onClick={() => handleRoleChange(u, 'operator')}
                            className="btn btn--secondary text-xs"
                          >
                            {isBusy ? 'Saving…' : 'Assign as operator'}
                          </button>
                        </>
                      )}
                      {u.role === 'staff' && (
                        <>
                          <button
                            type="button"
                            disabled={isBusy || isSelf}
                            onClick={() => handleRoleChange(u, 'student')}
                            className="btn btn--secondary text-xs"
                          >
                            {isBusy ? 'Saving…' : 'Set as student'}
                          </button>
                          <button
                            type="button"
                            disabled={isBusy || isSelf}
                            onClick={() => handleRoleChange(u, 'operator')}
                            className="btn btn--secondary text-xs"
                          >
                            {isBusy ? 'Saving…' : 'Assign as operator'}
                          </button>
                        </>
                      )}
                      {u.role === 'operator' && !isSelf && (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => handleRoleChange(u, 'staff')}
                          className="btn btn--secondary text-xs"
                        >
                          {isBusy ? 'Saving…' : 'Set as staff'}
                        </button>
                      )}
                    </div>
                  </li>
                )
              })}
            </ul>
          )}
        </section>
      )}
    </div>
  )
}
