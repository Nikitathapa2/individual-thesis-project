import {
  createContext, useCallback, useContext, useEffect, useMemo, useState,
} from 'react'
import * as api from '../api'

/**
 * Authentication state for the Sentira dashboard.
 *
 * Backed by the FastAPI + MongoDB auth API (see app/api/auth_routes.py). On
 * mount it restores the session from the stored bearer token by calling /me.
 * All mutating actions return { ok, error } so views can show inline messages.
 */

/** Two-letter avatar initials from a display name. */
export function initials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return '?'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

const AuthCtx = createContext(null)

export function AuthProvider({ children }) {
  const [account, setAccount] = useState(null)
  const [loading, setLoading] = useState(true)

  // Restore an existing session on first load.
  useEffect(() => {
    let alive = true
    if (!api.getToken()) { setLoading(false); return }
    api.getMe()
      .then((res) => { if (alive) setAccount(res.user) })
      .catch(() => { api.setToken(null) })
      .finally(() => { if (alive) setLoading(false) })
    return () => { alive = false }
  }, [])

  const login = useCallback(async (email, password) => {
    try {
      const res = await api.login({ email, password })
      api.setToken(res.token)
      setAccount(res.user)
      return { ok: true }
    } catch (e) {
      return { ok: false, error: e.message }
    }
  }, [])

  const signup = useCallback(async (body) => {
    try {
      const res = await api.signup(body)
      api.setToken(res.token)
      setAccount(res.user)
      return { ok: true }
    } catch (e) {
      return { ok: false, error: e.message }
    }
  }, [])

  const logout = useCallback(async () => {
    try { await api.logoutApi() } catch { /* ignore */ }
    api.setToken(null)
    setAccount(null)
  }, [])

  const updateProfile = useCallback(async (patch) => {
    try {
      const res = await api.updateProfileApi(patch)
      setAccount(res.user)
      return { ok: true }
    } catch (e) {
      return { ok: false, error: e.message }
    }
  }, [])

  const changePassword = useCallback(async (current, next) => {
    try {
      await api.changePasswordApi({ current, new: next })
      return { ok: true }
    } catch (e) {
      return { ok: false, error: e.message }
    }
  }, [])

  const value = useMemo(() => ({
    account,
    authed: !!account,
    loading,
    initials: initials(account?.name),
    login,
    signup,
    logout,
    updateProfile,
    changePassword,
  }), [account, loading, login, signup, logout, updateProfile, changePassword])

  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthCtx)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
