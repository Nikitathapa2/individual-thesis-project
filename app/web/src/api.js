// Tiny fetch wrappers for the FastAPI backend.
const j = (url, opts) => fetch(url, opts).then((r) => {
  if (!r.ok) throw new Error(`${r.status}`)
  return r.json()
})

// --- auth token store --------------------------------------------------------
const TOKEN_KEY = 'sentira-token'
export const getToken = () => { try { return localStorage.getItem(TOKEN_KEY) } catch { return null } }
export const setToken = (t) => {
  try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) } catch { /* ignore */ }
}
const authHeaders = () => {
  const t = getToken()
  return t ? { Authorization: `Bearer ${t}` } : {}
}

// Like `j`, but surfaces the server's error `detail` message when present.
const jx = async (url, opts) => {
  const r = await fetch(url, opts)
  let data = null
  try { data = await r.json() } catch { /* no body */ }
  if (!r.ok) throw new Error((data && data.detail) || `Request failed (${r.status})`)
  return data
}

const jsonBody = (body, withAuth) => ({
  method: body.method || 'POST',
  headers: { 'Content-Type': 'application/json', ...(withAuth ? authHeaders() : {}) },
  body: JSON.stringify(body.data),
})

// --- authentication ----------------------------------------------------------
export const signup = (data) => jx('/api/auth/signup', jsonBody({ data }, false))
export const login = (data) => jx('/api/auth/login', jsonBody({ data }, false))
export const getMe = () => jx('/api/auth/me', { headers: authHeaders() })
export const updateProfileApi = (data) =>
  jx('/api/auth/profile', jsonBody({ method: 'PATCH', data }, true))
export const changePasswordApi = (data) =>
  jx('/api/auth/change-password', jsonBody({ data }, true))
export const logoutApi = () => jx('/api/auth/logout', { method: 'POST', headers: authHeaders() })

export const getOverview = () => j('/api/overview')
export const getKeywords = () => j('/api/keywords')
export const getVideos = () => j('/api/videos')
export const getModels = () => j('/api/models')
export const getComments = (kind, q, sort) =>
  j(`/api/comments?kind=${kind}&q=${encodeURIComponent(q)}&sort=${sort}`)
export const classify = (text) =>
  j('/api/classify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })

// --- automated news pipeline (Stage 9) --------------------------------------
export const getNewsStats = () => j('/api/news/stats')
export const getNewsTimeline = () => j('/api/news/timeline')
export const getNewsMap = () => j('/api/news/map')
export const getNewsEvents = (limit = 200) => j(`/api/news/events?limit=${limit}`)
export const getNewsSources = () => j('/api/news/sources')
export const getNewsRuns = (limit = 20) => j(`/api/news/runs?limit=${limit}`)
export const getNewsLogs = (limit = 100) => j(`/api/news/logs?limit=${limit}`)
export const searchNews = (params = {}) => {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString()
  return j(`/api/news/search?${qs}`)
}
export const refreshNews = () => j('/api/news/refresh', { method: 'POST' })
