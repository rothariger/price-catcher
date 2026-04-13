import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT token if present
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto-refresh on 401
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post('/api/auth/token/refresh/', { refresh })
          localStorage.setItem('access_token', data.access)
          original.headers.Authorization = `Bearer ${data.access}`
          return api(original)
        } catch {
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
        }
      }
    }
    return Promise.reject(error)
  },
)

// ── Catalog ───────────────────────────────────────────────────────────────────
export const searchCanonical = (q: string) =>
  api.get('/search/', { params: { q } }).then((r) => r.data)

export const getCanonical = (id: number) =>
  api.get(`/canonical/${id}/`).then((r) => r.data)

export const getCanonicalPriceHistory = (id: number, supermarket?: string) =>
  api.get(`/canonical/${id}/prices/`, { params: supermarket ? { supermarket } : {} }).then((r) => r.data)

export const getSupermarkets = () =>
  api.get('/supermarkets/').then((r) => r.data)

// ── Alerts ────────────────────────────────────────────────────────────────────
export const createAnonymousAlert = (payload: {
  email: string
  canonical_product: number
  target_price: string
}) => api.post('/alerts/anonymous/', payload).then((r) => r.data)

export const createAlert = (payload: {
  canonical_product: number
  target_price: string
}) => api.post('/alerts/', payload).then((r) => r.data)

export const listAlerts = () =>
  api.get('/alerts/').then((r) => r.data)

export const deleteAlert = (id: number) =>
  api.delete(`/alerts/${id}/`)

export const getAlertByToken = (token: string) =>
  api.get(`/alerts/manage/${token}/`).then((r) => r.data)

export const cancelAlertByToken = (token: string) =>
  api.delete(`/alerts/cancel/${token}/`).then((r) => r.data)

// ── Auth ──────────────────────────────────────────────────────────────────────
export const login = (username: string, password: string) =>
  api.post('/auth/token/', { username, password }).then((r) => r.data)

export const register = (username: string, email: string, password: string) =>
  api.post('/auth/register/', { username, email, password }).then((r) => r.data)

export const getMe = () =>
  api.get('/auth/me/').then((r) => r.data)

export default api
