/**
 * One API client for every endpoint in architecture section 6.
 *
 * Errors are normalised to {status, code, message} so screens never parse raw JSON.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

export class NetworkError extends Error {
  constructor() {
    super('Could not reach the app server. Check that the local backend is running.')
    this.name = 'NetworkError'
  }
}

export async function request(path, { method = 'GET', body, token } = {}) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new NetworkError()
  }

  const text = await response.text()
  let payload = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      payload?.code ?? 'error',
      payload?.message ?? 'The request failed.',
    )
  }
  return payload
}

export function loginRequest(email, password) {
  return request('/auth/login', {
    method: 'POST',
    body: { email, password },
  })
}

export function getPublicZones() {
  return request('/auth/zones')
}

export function registerRequest(payload) {
  return request('/auth/register', {
    method: 'POST',
    body: payload,
  })
}

export function getMe(token) {
  return request('/me', { token })
}

export function getZones(token) {
  return request('/zones', { token })
}

export function decideIncident(incidentId, { decision, note }, token) {
  return request(`/incidents/${incidentId}/decision`, {
    method: 'POST',
    body: { decision, note: note ?? '' },
    token,
  })
}

export function createAlert(payload, token) {
  return request('/alerts', {
    method: 'POST',
    body: payload,
    token,
  })
}

export { API_BASE_URL }
