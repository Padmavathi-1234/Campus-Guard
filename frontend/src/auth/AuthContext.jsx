import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { loginRequest, registerRequest } from '../api/client.js'
import { clearSession, loadSession, saveSession } from './storage.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => loadSession())

  const login = useCallback(async (email, password) => {
    const data = await loginRequest(email, password)
    saveSession(data.access_token, data.user)
    setSession({ token: data.access_token, user: data.user })
    return data.user
  }, [])

  const register = useCallback(async (payload) => {
    const data = await registerRequest(payload)
    saveSession(data.access_token, data.user)
    setSession({ token: data.access_token, user: data.user })
    return data.user
  }, [])

  const logout = useCallback(() => {
    clearSession()
    setSession({ token: null, user: null })
  }, [])

  const value = useMemo(
    () => ({
      token: session.token,
      user: session.user,
      isAuthenticated: Boolean(session.token && session.user),
      login,
      register,
      logout,
    }),
    [session, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider.')
  }
  return ctx
}
