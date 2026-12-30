import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import apiClient, {
  clearTokens,
  getAccessToken,
  setTokens,
} from '../api/client'

const AuthContext = createContext(null)

export function getHomeRouteForRole(role) {
  if (role === 'patient') return '/patient/dashboard'
  if (role === 'doctor') return '/doctor/dashboard'
  if (role === 'admin') return '/admin/doctors'
  return '/login'
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [permissions, setPermissions] = useState([])
  const [patientProfile, setPatientProfile] = useState(null)
  const [loading, setLoading] = useState(true)

  const logout = useCallback(() => {
    clearTokens()
    setUser(null)
    setPermissions([])
    setPatientProfile(null)
  }, [])

  const fetchCurrentUser = useCallback(async () => {
    const response = await apiClient.get('/api/v1/auth/me')
    const data = response.data
    setUser(data.user)
    setPermissions(data.permissions || [])
    setPatientProfile(data.patient_profile || null)
    return data
  }, [])

  useEffect(() => {
    let active = true

    async function initAuth() {
      const token = getAccessToken()
      if (!token) {
        if (active) setLoading(false)
        return
      }
      try {
        await fetchCurrentUser()
      } catch {
        clearTokens()
        if (active) {
          setUser(null)
          setPermissions([])
          setPatientProfile(null)
        }
      } finally {
        if (active) setLoading(false)
      }
    }

    initAuth()

    const handleExpired = () => logout()
    window.addEventListener('auth:session-expired', handleExpired)
    return () => {
      active = false
      window.removeEventListener('auth:session-expired', handleExpired)
    }
  }, [fetchCurrentUser, logout])

  const login = useCallback(
    async (email, password) => {
      const response = await apiClient.post('/api/v1/auth/login', {
        email: email.trim(),
        password,
      })
      const { access_token, refresh_token, user: loggedInUser } = response.data
      setTokens(access_token, refresh_token)
      setUser(loggedInUser)
      try {
        const me = await fetchCurrentUser()
        return me.user
      } catch {
        return loggedInUser
      }
    },
    [fetchCurrentUser]
  )

  const value = {
    user,
    permissions,
    patientProfile,
    loading,
    isAuthenticated: Boolean(user),
    login,
    logout,
    refreshUser: fetchCurrentUser,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return ctx
}
