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

export function getPendingIncidents(token, status = 'pending') {
  const query = status ? `?status=${encodeURIComponent(status)}` : ''
  return request(`/incidents${query}`, { token })
}

export function getIncidentById(incidentId, token) {
  return request(`/incidents/${incidentId}`, { token })
}
