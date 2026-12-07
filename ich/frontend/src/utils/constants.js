export const ROLE_LABELS = {
  sysadmin: '系统管理员',
  admin: '管理员',
  manager: '项目管理者',
  user: '普通用户'
}

export const ROLE_OPTIONS = Object.entries(ROLE_LABELS).map(([value, label]) => ({ value, label }))

export const STATUS_LABELS = {
  draft: '草稿',
  pending: '待审核',
  published: '已发布',
  rejected: '已驳回',
  archived: '已归档'
}

export const STATUS_OPTIONS = Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label }))

export const STATUS_TYPES = {
  draft: 'info',
  pending: 'warning',
  published: 'success',
  rejected: 'danger',
  archived: 'info'
}

export const LEVELS = ['国家级', '省级', '市级', '县级']

export const LEVEL_OPTIONS = LEVELS.map((value) => ({ value, label: value }))

export const VISIBILITY_LABELS = {
  public: '公开',
  internal: '不公开'
}

export const USER_STATUS_LABELS = {
  active: '启用',
  disabled: '已禁用',
  deleted: '已注销'
}

export const USER_STATUS_TYPES = {
  active: 'success',
  disabled: 'warning',
  deleted: 'info'
}

export const CERT_STATUS_LABELS = {
  pending: '待审批',
  approved: '已通过',
  rejected: '已驳回',
  revoked: '已撤销'
}

export const CERT_STATUS_TYPES = {
  pending: 'warning',
  approved: 'success',
  rejected: 'danger',
  revoked: 'info'
}

export const AI_MODE_LABELS = {
  rag: 'RAG 生成',
  retrieval: '检索降级',
  keyword: '关键词检索',
  reject: '超出范围'
}

export const ROLE_HOME = {
  sysadmin: '/admin/dashboard',
  admin: '/admin/dashboard',
  manager: '/admin/projects',
  user: '/'
}

export const PAGE_SIZE = 12