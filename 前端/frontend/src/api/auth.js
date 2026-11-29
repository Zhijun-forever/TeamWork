import { http, resetCsrf } from './http'

export const authApi = {
  login: (payload) => http.post('/auth/login', payload),
  register: (payload) => http.post('/auth/register', payload),
  logout: () => http.post('/auth/logout').finally(resetCsrf)
}

export const meApi = {
  get: () => http.get('/me'),
  updateProfile: (payload) => http.post('/me', { action: 'profile', ...payload }),
  updatePassword: (payload) => http.post('/me', { action: 'password', ...payload }),
  deactivate: () => http.post('/me', { action: 'deactivate' })
}