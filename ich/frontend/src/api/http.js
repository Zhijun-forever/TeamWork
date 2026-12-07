import axios from 'axios'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

export class ApiError extends Error {
  constructor(message, status = 0, code = 'ERROR', data = null) {
    super(message || '请求失败')
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.data = data
  }
}

const plain = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 15000
})

const client = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 15000
})

let csrfToken = ''

export function resetCsrf() {
  csrfToken = ''
}

async function ensureCsrf() {
  if (csrfToken) return csrfToken
  const response = await plain.get('/csrf')
  const payload = response.data || {}
  csrfToken = payload?.data?.csrf_token || payload?.csrf_token || ''
  return csrfToken
}

client.interceptors.request.use(async (config) => {
  const method = String(config.method || 'get').toLowerCase()
  if (!['get', 'head', 'options'].includes(method)) {
    const token = await ensureCsrf()
    if (token) config.headers['X-CSRFToken'] = token
  }
  return config
})

function normalizeAxiosError(error) {
  const response = error?.response
  const payload = response?.data
  const message =
    payload?.message ||
    (error?.code === 'ECONNABORTED' ? '请求超时，请稍后重试' : '') ||
    (response ? `请求失败（${response.status}）` : '网络异常，请检查服务是否可用')
  const apiError = new ApiError(message, response?.status || 0, payload?.code || 'NETWORK_ERROR', payload?.data)
  if (response?.status === 401) {
    csrfToken = ''
  }
  if (response?.status === 401 && typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('feiyi:unauthorized'))
  }
  return apiError
}

function unwrap(payload) {
  if (payload && typeof payload === 'object' && Object.prototype.hasOwnProperty.call(payload, 'code')) {
    if (payload.code !== 'OK') {
      throw new ApiError(payload.message || '请求失败', 200, payload.code, payload.data)
    }
    return payload.data
  }
  return payload
}

export async function request(method, url, options = {}) {
  const { data, params, responseType, headers } = options
  try {
    const response = await client.request({
      method,
      url,
      data,
      params,
      responseType: responseType || 'json',
      headers
    })
    if (responseType === 'blob') return response.data
    return unwrap(response.data)
  } catch (error) {
    if (error instanceof ApiError) throw error
    throw normalizeAxiosError(error)
  }
}

export const http = {
  get: (url, params) => request('get', url, { params }),
  post: (url, data, options = {}) => request('post', url, { data, ...options }),
  put: (url, data) => request('put', url, { data }),
  delete: (url, params) => request('delete', url, { params })
}

export async function downloadFile(url, filename) {
  const blob = await request('get', url, { responseType: 'blob' })
  const objectUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = filename || 'download'
  link.click()
  URL.revokeObjectURL(objectUrl)
}