import { http, downloadFile } from './http'

export const projectsApi = {
  list: (params) => http.get('/projects', params),
  get: (id) => http.get(`/projects/${id}`),
  create: (formData) => http.post('/projects/new', formData),
  update: (id, formData) => http.post(`/projects/${id}/edit`, formData),
  status: (id, action, comment = '') => http.post(`/projects/${id}/status`, { action, comment })
}

export const statsApi = {
  get: () => http.get('/stats')
}

export const dashboardApi = {
  get: () => http.get('/admin/dashboard')
}

export const editRequestsApi = {
  list: (params) => http.get('/admin/edit-requests', params),
  review: (id, action, comment = '') =>
    http.post(`/admin/edit-requests/${id}`, { action, comment })
}

export const backupApi = {
  download: () => downloadFile('/admin/backup', 'feiyi-backup.zip')
}