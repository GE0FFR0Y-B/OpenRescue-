// Client API minimal. Les erreurs portent un code stable traduit par l'interface (i18n).
const BASE = '/api/v1'
let token = sessionStorage.getItem('or_token') || null
let onUnauthorized = () => {}

export const setToken = (t) => {
  token = t
  t ? sessionStorage.setItem('or_token', t) : sessionStorage.removeItem('or_token')
}
export const getToken = () => token
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn }

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail?.code || 'unknown')
    this.status = status
    this.code = detail?.code || 'unknown'
    this.params = detail?.params || {}
    this.fields = detail?.fields || []
  }
}

export async function api(path, { method = 'GET', body, form, headers = {}, raw = false } = {}) {
  const h = { ...headers }
  if (token) h.Authorization = `Bearer ${token}`
  let payload
  if (form) payload = form
  else if (body !== undefined) { h['Content-Type'] = 'application/json'; payload = JSON.stringify(body) }
  let res
  try {
    res = await fetch(BASE + path, { method, headers: h, body: payload })
  } catch {
    throw new ApiError(0, { code: 'network_error' })
  }
  if (raw && res.ok) return res
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const e = new ApiError(res.status, data.detail)
    if (res.status === 401 && ['session_expired', 'invalid_token', 'not_authenticated'].includes(e.code)) onUnauthorized(e)
    throw e
  }
  return data
}

export async function download(path, filename) {
  const res = await api(path, { raw: true })
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename; a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export const qs = (o) => {
  const p = new URLSearchParams()
  Object.entries(o).forEach(([k, v]) => { if (v !== '' && v != null) p.set(k, v) })
  const s = p.toString()
  return s ? `?${s}` : ''
}
