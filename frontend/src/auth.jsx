import { createContext, useContext, useEffect, useState } from 'react'
import { api, setToken } from './api'

const AuthContext = createContext(null)
const KEY = 'krikbuzz-session'

function loadSession() {
  try {
    const session = JSON.parse(localStorage.getItem(KEY))
    if (session?.token) setToken(session.token)
    return session
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(loadSession)

  function save(next) {
    setToken(next?.token)
    setSession(next)
    try {
      if (next) localStorage.setItem(KEY, JSON.stringify(next))
      else localStorage.removeItem(KEY)
    } catch { /* private mode: stay logged in for this tab only */ }
  }

  // An expired token logs the user out instead of failing silently.
  useEffect(() => {
    const id = api.interceptors.response.use(undefined, (error) => {
      const url = error.config?.url || ''
      if (error.response?.status === 401 && !url.startsWith('/auth/')) save(null)
      return Promise.reject(error)
    })
    return () => api.interceptors.response.eject(id)
  }, [])

  return (
    <AuthContext.Provider value={{ user: session?.user ?? null, login: save, logout: () => save(null) }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
