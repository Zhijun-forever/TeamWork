import { http } from './http'

export const usersApi = {
  list: (params) => http.get('/admin/users', params),
  create: (payload) => http.post('/admin/users', payload),
  update: (id, payload) => http.post(`/admin/users/${id}`, payload)
}

export const certificationsApi = {
  mine: (params) => http.get('/manager/certifications', params),
  list: (params) => http.get('/admin/certifications', params),
  apply: (payload) => http.post('/manager/certifications', { action: 'apply', ...payload }),
  cancel: (id) => http.post('/manager/certifications', { action: 'cancel', id }),
  review: (id, action, comment = '') =>
    http.post(`/admin/certifications/${id}`, { action, comment })
}

export const taxonomyApi = {
  get: () => http.get('/admin/taxonomy'),
  options: () => http.get('/taxonomy'),
  save: (payload) => http.post('/admin/taxonomy', payload)
}

export const aiApi = {
  quota: () => http.get('/ai/quota'),
  chat: (question) => http.post('/ai/chat', { question }),
  rebuild: () => http.post('/admin/ai/rebuild'),
  logs: (params) => http.get('/admin/ai/logs', params)
}

export const opsApi = {
  get: (tab = 'stats', page = 1) => http.get('/admin/ops', { tab, page }),
  backup: () => http.post('/admin/backup')
}