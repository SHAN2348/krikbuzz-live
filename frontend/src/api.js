import axios from 'axios'

export const API_URL = (import.meta.env.VITE_API_URL || 'https://krikbuzz-live-global.onrender.com')
  .replace(/\/$/, '')
export const WS_URL = API_URL.replace(/^http/, 'ws')

// Long timeout: a sleeping free server takes about a minute to wake.
export const api = axios.create({ baseURL: `${API_URL}/api`, timeout: 75000 })

export function setToken(token) {
  if (token) api.defaults.headers.common.Authorization = `Bearer ${token}`
  else delete api.defaults.headers.common.Authorization
}

export function errorText(error) {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join('. ')
  return 'Could not reach the server. Check your connection and try again.'
}
