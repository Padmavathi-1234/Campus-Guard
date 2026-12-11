import { getZones, request } from './client.js'

export { getZones }

export function submitIncident(payload, token) {
  return request('/incidents', {
    method: 'POST',
    body: payload,
    token,
  })
}

export function getMyIncidents(token) {
  return request('/incidents/mine', { token })
}

export function getPendingIncidents(token, status = 'pending', zoneId = null) {
  const params = new URLSearchParams()
  if (status) params.set('status', status)
  if (zoneId) params.set('zone_id', String(zoneId))
  const qs = params.toString()
  return request(`/incidents${qs ? `?${qs}` : ''}`, { token })
}

export function getIncidentById(incidentId, token) {
  return request(`/incidents/${incidentId}`, { token })
}
