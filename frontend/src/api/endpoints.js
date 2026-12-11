import { request } from './client.js'

export function getActiveAlerts(token, zoneId = null) {
  const query = zoneId ? `?zone_id=${encodeURIComponent(zoneId)}` : ''
  return request(`/alerts/active${query}`, { token })
}

export function acknowledgeAlert(alertId, token) {
  return request(`/alerts/${alertId}/acknowledge`, {
    method: 'POST',
    token,
  })
}

export function getOperatorAlerts(token, status = null, zoneId = null) {
  const params = new URLSearchParams()
  if (status) params.set('status', status)
  if (zoneId) params.set('zone_id', String(zoneId))
  const qs = params.toString()
  return request(`/alerts${qs ? `?${qs}` : ''}`, { token })
}

export function postAlertUpdate(alertId, message, token) {
  return request(`/alerts/${alertId}/updates`, {
    method: 'POST',
    body: { message },
    token,
  })
}

export function updateAlertStatus(alertId, status, token) {
  return request(`/alerts/${alertId}/status`, {
    method: 'PATCH',
    body: { status },
    token,
  })
}

export function getAlertResponses(alertId, token) {
  return request(`/alerts/${alertId}/responses`, { token })
}

export function getAuditLogs(token, { entity = '', action = '', limit = 25, offset = 0 } = {}) {
  const params = new URLSearchParams()
  if (entity) params.set('entity', entity)
  if (action) params.set('action', action)
  params.set('limit', String(limit))
  params.set('offset', String(offset))
  return request(`/audit?${params.toString()}`, { token })
}

export function getDeadLetters(token, { alertId = null, status = '' } = {}) {
  const params = new URLSearchParams()
  if (alertId) params.set('alert_id', String(alertId))
  if (status) params.set('status', status)
  const qs = params.toString()
  return request(`/dead-letters${qs ? `?${qs}` : ''}`, { token })
}

export function redriveDeadLetter(deadLetterId, token) {
  return request(`/dead-letters/${deadLetterId}/redrive`, {
    method: 'POST',
    token,
  })
}

export function getUsers(token) {
  return request('/users', { token })
}

export function createUser(payload, token) {
  return request('/users', {
    method: 'POST',
    body: payload,
    token,
  })
}

export function updateUserRole(userId, payload, token) {
  return request(`/users/${userId}/role`, {
    method: 'PATCH',
    body: payload,
    token,
  })
}

export function requestAssistance(alertId, note, token) {
  return request(`/alerts/${alertId}/assist`, {
    method: 'POST',
    body: { note: note ?? '' },
    token,
  })
}

export function getAlertAssistanceRequests(alertId, token) {
  return request(`/alerts/${alertId}/assist`, { token })
}

export function handleAssistanceRequest(requestId, token) {
  return request(`/alerts/assist/${requestId}`, {
    method: 'PATCH',
    token,
  })
}

export function markIncidentDuplicate(incidentId, { duplicate_of_id, note }, token) {
  return request(`/incidents/${incidentId}/duplicate`, {
    method: 'POST',
    body: { duplicate_of_id, note: note ?? '' },
    token,
  })
}

export function getSafetyUpdates(token, zoneId = null) {
  const query = zoneId ? `?zone_id=${encodeURIComponent(zoneId)}` : ''
  return request(`/safety-updates${query}`, { token })
}

export function publishSafetyUpdate(payload, token) {
  return request('/safety-updates', {
    method: 'POST',
    body: payload,
    token,
  })
}
