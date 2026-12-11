const SESSION_KEY = 'campusguard.session'

export function loadSession() {
  try {
    const raw = window.sessionStorage.getItem(SESSION_KEY)
    if (!raw) return { token: null, user: null }
    const parsed = JSON.parse(raw)
    if (typeof parsed?.token === 'string' && parsed?.user && typeof parsed.user === 'object') {
      return { token: parsed.token, user: parsed.user }
    }
  } catch {
    // Ignore corrupt sessionStorage entries and fall back to signed-out state.
  }
  return { token: null, user: null }
}

export function saveSession(token, user) {
  try {
    window.sessionStorage.setItem(SESSION_KEY, JSON.stringify({ token, user }))
  } catch {
    // Ignore storage quota/availability errors in restricted contexts.
  }
}

export function clearSession() {
  try {
    window.sessionStorage.removeItem(SESSION_KEY)
  } catch {
    // Ignore storage errors when clearing session.
  }
}
