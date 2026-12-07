import { http } from './http'

/** 客户端公开配置（腾讯地图 key / 默认中心点） */
export const configApi = {
  get: () => http.get('/config')
}

/** 项目留言（登录用户可发；默认展示前三条，按点赞数排序） */
export const commentsApi = {
  list: (projectId, params) => http.get(`/projects/${projectId}/comments`, params),
  create: (projectId, content) => http.post(`/projects/${projectId}/comments`, { content }),
  like: (commentId) => http.post(`/comments/${commentId}/like`),
  reply: (commentId, content) => http.post(`/comments/${commentId}/replies`, { content })
}

/** 腾讯地图服务端代理（地址 ↔ 坐标，后台表单定位用） */
export const mapApi = {
  geocode: (address) => http.get('/map/geocode', { address }),
  reverse: (lng, lat) => http.get('/map/reverse', { lng, lat })
}