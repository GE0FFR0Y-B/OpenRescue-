import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { api, setToken, getToken, setUnauthorizedHandler } from './api.js'
import { useI18n } from './i18n/index.jsx'

const Ctx = createContext(null)

export function AuthProvider({ children }) {
  const { setLang } = useI18n()
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)
  const [notice, setNotice] = useState(null)

  const applyUser = useCallback((u) => { setUser(u); if (u?.lang) setLang(u.lang) }, [setLang])
  const clear = useCallback((msg) => { setToken(null); setUser(null); if (msg) setNotice(msg) }, [])

  useEffect(() => {
    setUnauthorizedHandler(() => clear('session_expired'))
    if (!getToken()) { setReady(true); return }
    api('/auth/me').then(applyUser).catch(() => clear()).finally(() => setReady(true))
  }, [applyUser, clear])

  const login = async (username, password, otp) => {
    const r = await api('/auth/login', { method: 'POST', body: { username, password, otp: otp || '' } })
    if (r.mfa_required) return { mfa: true }
    setToken(r.access_token); applyUser(r.user); setNotice(null)
    return { user: r.user }
  }
  const logout = async () => { try { await api('/auth/logout', { method: 'POST' }) } catch { /* ignore */ } clear() }
  const can = (perm) => !!user?.permissions?.includes(perm)
  const refresh = () => api('/auth/me').then(applyUser)

  return <Ctx.Provider value={{ user, ready, login, logout, can, refresh, notice, setNotice }}>{children}</Ctx.Provider>
}

export const useAuth = () => useContext(Ctx)
