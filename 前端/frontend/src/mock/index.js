/* 开发期 mock（严格 V1.1 14 表口径）。
 * 数据来自 frontend/mock/*.json，图片由 vite 插件从项目根目录 media/ 提供。
 * 不包含资源库、传承人、通知、media_file 等 V1.1 之外的业务。
 */
import { cleanText, mediaUrl } from '@/utils/format'

const SESSION_KEY = 'feiyi.mock.session'
const PAGE_SIZE = 12

class MockError extends Error {
  constructor(status, message, code = 'ERROR', data = null) {
    super(message)
    this.name = 'MockError'
    this.status = status
    this.code = code
    this.data = data
  }
}

const state = {
  ready: false,
  projects: [],
  stats: null,
  taxonomy: { regions: [], categories: [], tags: [] },
  users: [],
  session: null,
  certifications: [],
  editRequests: [],
  auditLogs: [],
  chatLogs: [],
  chat: { remaining: 15, date: today() },
  seq: { project: 0, user: 100, certification: 100 }
}

let initPromise = null

function today() {
  return new Date().toISOString().slice(0, 10)
}

function ok(data) {
  return { code: 'OK', message: 'success', data }
}

function fail(status, message, code) {
  throw new MockError(status, message, code)
}

function dateOffset(days, hour = 10) {
  const date = new Date()
  date.setDate(date.getDate() - days)
  date.setHours(hour, (days * 7) % 60, 0, 0)
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function uniq(values) {
  return Array.from(new Set(values.filter(Boolean)))
}

async function loadJson(name) {
  const response = await fetch(`/mock/${name}.json`)
  if (!response.ok) throw new Error(`mock 数据加载失败：${name}`)
  return response.json()
}

function mapMedia(media) {
  return {
    id: media.path,
    url: mediaUrl(media.path),
    caption: '',
    mime: media.mime || 'image/jpeg',
    size: media.size || 0,
    is_cover: Boolean(media.is_cover)
  }
}

function buildProjects(rawProjects) {
  const owners = [
    { username: 'manager01', name: '赵敏' },
    { username: 'manager02', name: '钱进' },
    { username: 'manager03', name: '周文' },
    { username: 'manager04', name: '李承志' },
    { username: 'manager05', name: '王秀兰' }
  ]
  return rawProjects.map((raw, index) => {
    const status =
      index % 17 === 0
        ? 'pending'
        : index % 23 === 0
          ? 'draft'
          : index % 31 === 0
            ? 'archived'
            : index % 37 === 0
              ? 'rejected'
              : 'published'
    const age = status === 'pending' ? (index % 18) + 1 : (index * 37) % 240 + 1
    const owner = owners[index % owners.length]
    return {
      id: index + 1,
      title: raw.name,
      summary: cleanText(raw.summary),
      description: cleanText(raw.content || raw.summary),
      cover: raw.cover ? mediaUrl(raw.cover) : '',
      region: raw.region,
      province: raw.province,
      category: raw.category,
      batch: raw.batch || '',
      project_type: raw.type || '',
      level: '国家级',
      status,
      visibility: status === 'draft' ? 'internal' : 'public',
      owner,
      views: 1200 + ((index * 37) % 20000),
      created_at: dateOffset(age + 2),
      updated_at: dateOffset(age),
      archived_at: status === 'archived' ? dateOffset(Math.max(1, age - 5)) : null,
      protection_unit: raw.protection_unit || '',
      tags: raw.tags || [],
      media: (raw.media || []).map(mapMedia),
      source_url: raw.source_url || '',
      inheritance: raw.inheritance || '',
      history: raw.history || '',
      protection: raw.protection || ''
    }
  })
}

function initUsers() {
  const rows = [
    { username: 'sysadmin', real_name: '系统管理员', role: 'sysadmin', phone: '', email: 'sysadmin@example.org' },
    { username: 'admin01', real_name: '陈立', role: 'admin', phone: '13800000021', email: 'admin01@example.org' },
    { username: 'admin02', real_name: '陈雨桐', role: 'admin', phone: '13300001908', email: 'admin02@example.org' },
    { username: 'manager01', real_name: '赵敏', role: 'manager', phone: '13900003382', email: 'zhaomin@example.org' },
    { username: 'manager02', real_name: '钱进', role: 'manager', phone: '13700006615', email: 'qianjin@example.org' },
    { username: 'manager03', real_name: '周文', role: 'manager', phone: '13600001111', email: 'zhouwen@example.org' },
    { username: 'manager04', real_name: '李承志', role: 'manager', phone: '13500002222', email: 'lichengzhi@example.org' },
    { username: 'user01', real_name: '林晓', role: 'user', phone: '13600008842', email: 'linxiao@example.org' },
    { username: 'user02', real_name: '张弛', role: 'user', phone: '13400007756', email: 'zhangchi@example.org' }
  ]
  return rows.map((row, index) => ({
    id: index + 1,
    ...row,
    status: index === 8 ? 'disabled' : 'active',
    created_at: dateOffset(60 - index * 3),
    updated_at: dateOffset(1)
  }))
}

function initCertifications(projects) {
  const pick = (title, fallbackIndex) =>
    projects.find((item) => item.title.includes(title)) || projects[fallbackIndex]
  const rows = [
    { user_name: '王秀兰', username: 'manager05', unit: '黔东南州非遗中心', title: '苗族刺绣', status: 'pending', applied_at: dateOffset(1, 15) },
    { user_name: '李承志', username: 'manager04', unit: '龙泉青瓷博物馆', title: '龙泉青瓷', status: 'pending', applied_at: dateOffset(2, 10) },
    { user_name: '陈雨桐', username: 'manager03', unit: '苏州评弹团', title: '苏州评弹', status: 'pending', applied_at: dateOffset(1, 9) },
    { user_name: '赵敏', username: 'manager01', unit: '黔东南州非遗中心', title: '侗族大歌', status: 'approved', applied_at: dateOffset(26, 11) },
    { user_name: '周文', username: 'manager03', unit: '南京云锦研究所', title: '南京云锦', status: 'approved', applied_at: dateOffset(30, 9) },
    { user_name: '钱进', username: 'manager02', unit: '潍坊市非遗保护中心', title: '潍坊风筝', status: 'rejected', applied_at: dateOffset(34, 14) }
  ]
  return rows.map((row, index) => {
    const project = pick(row.title, index + 5)
    return {
      id: 18 + index,
      ...row,
      project_id: project?.id || 1,
      project_title: project?.title || row.title,
      comment: row.status === 'rejected' ? '单位证明材料需补充盖章页。' : ''
    }
  })
}

function initEditRequests(projects) {
  return [
    {
      id: 7,
      project_id: projects[5]?.id || 6,
      project_title: projects[5]?.title || '藏医药浴法',
      requester_name: 'manager05',
      reason: '补充 2026 年度传承活动记录与 2 张现场照片，需恢复编辑权限。',
      status: 'pending',
      created_at: dateOffset(1, 16)
    },
    {
      id: 6,
      project_id: projects[25]?.id || 26,
      project_title: projects[25]?.title || '土家族织锦技艺',
      requester_name: 'manager06',
      reason: '更正保护单位名称，原填写为旧机构名。',
      status: 'pending',
      created_at: dateOffset(2, 9)
    }
  ]
}

function initAuditLogs() {
  return [
    { id: 1, created_at: dateOffset(0, 10), username: 'admin01', action: '审核通过项目', target: '项目审核', ip: '127.0.0.1' },
    { id: 2, created_at: dateOffset(0, 10), username: 'admin01', action: '登录', target: '账号密码登录', ip: '127.0.0.1' },
    { id: 3, created_at: dateOffset(0, 9), username: 'manager01', action: '提交审核', target: '项目提交', ip: '127.0.0.1' },
    { id: 4, created_at: dateOffset(1, 3), username: 'sysadmin', action: '数据库备份', target: '备份文件', ip: '127.0.0.1' }
  ]
}

async function init() {
  if (state.ready) return
  if (initPromise) return initPromise
  initPromise = (async () => {
    const [rawProjects, stats, categories] = await Promise.all([
      loadJson('projects'),
      loadJson('stats'),
      loadJson('categories')
    ])
    state.projects = buildProjects(rawProjects)
    const publicProjects = state.projects.filter(
      (item) => item.status === 'published' && item.visibility === 'public'
    )
    const provinceCounts = new Map()
    const categoryCounts = new Map()
    publicProjects.forEach((item) => {
      provinceCounts.set(item.province, (provinceCounts.get(item.province) || 0) + 1)
      categoryCounts.set(item.category, (categoryCounts.get(item.category) || 0) + 1)
    })
    state.stats = {
      ...stats,
      projects: publicProjects.length,
      categories: categories.length,
      regions: provinceCounts.size,
      provinces: Array.from(provinceCounts, ([name, project_count]) => ({ name, project_count })).sort(
        (a, b) => b.project_count - a.project_count
      ),
      category_stats: Array.from(categoryCounts, ([name, project_count]) => ({ name, project_count })).sort(
        (a, b) => b.project_count - a.project_count
      )
    }
    state.taxonomy = {
      regions: state.stats.provinces.map((item, index) => ({ id: index + 1, name: item.name, project_count: item.project_count })),
      categories: categories.map((item, index) => ({ id: index + 1, name: item.name, project_count: item.project_count })),
      tags: uniq(state.projects.flatMap((item) => item.tags)).map((name, index) => ({ id: index + 1, name }))
    }
    state.users = initUsers()
    state.certifications = initCertifications(state.projects)
    state.editRequests = initEditRequests(state.projects)
    state.auditLogs = initAuditLogs()
    state.chatLogs = [
      { id: 1, question: '贵州有哪些传统音乐类项目？', mode: 'rag', remaining: 12, created_at: dateOffset(0, 9), user: 'user01' },
      { id: 2, question: '苗族刺绣和侗族大歌有什么区别？', mode: 'rag', remaining: 11, created_at: dateOffset(0, 9), user: 'user01' },
      { id: 3, question: '今天天气怎么样？', mode: 'reject', remaining: 10, created_at: dateOffset(1, 16), user: 'user02' }
    ]
    try {
      const saved = JSON.parse(localStorage.getItem(SESSION_KEY) || 'null')
      if (saved && saved.username) {
        const user = state.users.find((item) => item.username === saved.username)
        if (user && user.status === 'active') state.session = user
      }
    } catch {
      state.session = null
    }
    state.seq.project = Math.max(0, ...state.projects.map((item) => item.id))
    state.ready = true
  })()
  return initPromise
}

function requireLogin() {
  if (!state.session) fail(401, '请先登录', 'UNAUTHORIZED')
  return state.session
}

function requireRole(...roles) {
  const user = requireLogin()
  if (!roles.includes(user.role)) fail(403, '当前角色无权执行此操作', 'FORBIDDEN')
  return user
}

function isStaff(user) {
  return user && ['sysadmin', 'admin'].includes(user.role)
}

function canManageProject(user, project) {
  if (!user || !project) return false
  if (isStaff(user)) return true
  return user.role === 'manager' && project.owner?.username === user.username
}

function paginate(items, params = {}) {
  const page = Math.max(1, Number(params.page || 1))
  const perPage = Math.max(1, Number(params.per_page || PAGE_SIZE))
  const start = (page - 1) * perPage
  return { items: items.slice(start, start + perPage), total: items.length, page, per_page: perPage }
}

function sortProjects(items, sort = 'updated_at', order = 'desc') {
  const allowed = ['views', 'updated_at', 'created_at', 'archived_at']
  const key = allowed.includes(sort) ? sort : 'updated_at'
  const direction = order === 'asc' ? 1 : -1
  return items.slice().sort((a, b) => {
    const av = a[key]
    const bv = b[key]
    if (av == null && bv == null) return a.id - b.id
    if (av == null) return 1
    if (bv == null) return -1
    if (av === bv) return a.id - b.id
    return String(av) > String(bv) ? direction : -direction
  })
}

function projectList(params = {}) {
  const user = state.session
  const scope = params.scope || 'public'
  let items = state.projects.slice()
  if (scope === 'public') {
    items = items.filter((item) => item.status === 'published' && item.visibility === 'public')
  } else if (scope === 'mine') {
    if (!user) fail(401, '请先登录', 'UNAUTHORIZED')
    items = items.filter((item) => item.owner?.username === user.username)
  } else if (scope === 'all') {
    if (!isStaff(user)) fail(403, '无权查看全部项目', 'FORBIDDEN')
  } else {
    fail(400, '非法 scope', 'VALIDATION_ERROR')
  }
  if (params.q) {
    const q = String(params.q).trim().toLowerCase()
    items = items.filter((item) =>
      [item.title, item.summary, item.region, item.category, String(item.id)].join(' ').toLowerCase().includes(q)
    )
  }
  if (params.status) items = items.filter((item) => item.status === params.status)
  if (params.region) items = items.filter((item) => item.region.includes(params.region))
  if (params.category) items = items.filter((item) => item.category === params.category)
  if (params.level) items = items.filter((item) => item.level === params.level)
  if (params.tag) items = items.filter((item) => item.tags.includes(params.tag))
  return paginate(sortProjects(items, params.sort, params.order), params)
}

function projectDetail(id) {
  const project = state.projects.find((item) => item.id === Number(id))
  if (!project) fail(404, '项目不存在', 'NOT_FOUND')
  const user = state.session
  const visible =
    (project.status === 'published' && project.visibility === 'public') ||
    canManageProject(user, project) ||
    isStaff(user)
  if (!visible) fail(403, '无权查看该项目', 'FORBIDDEN')
  project.views += 1
  return {
    project: { ...project },
    detail: {
      content: project.description,
      history: project.history || `该项目于 ${project.batch || '国家级名录'} 公布，所属门类为${project.category}。`,
      inheritance: project.inheritance || '',
      protection: project.protection || `保护单位为${project.protection_unit || '未标注'}。`,
      source_url: project.source_url
    },
    tags: project.tags,
    media: project.media,
    review_records: [],
    permissions: {
      can_edit: canManageProject(user, project) && project.status !== 'archived',
      can_review: isStaff(user) && project.status === 'pending',
      can_archive: isStaff(user) && project.status === 'published',
      can_restore: isStaff(user) && project.status === 'archived',
      can_submit: canManageProject(user, project) && ['draft', 'rejected'].includes(project.status)
    }
  }
}

function applyProjectStatus(id, action, comment) {
  const user = requireLogin()
  const project = state.projects.find((item) => item.id === Number(id))
  if (!project) fail(404, '项目不存在', 'NOT_FOUND')
  if (!canManageProject(user, project) && !isStaff(user)) fail(403, '无权操作该项目', 'FORBIDDEN')
  const from = project.status
  if (action === 'submit') {
    if (!['draft', 'rejected'].includes(project.status)) fail(409, '当前状态不能提交审核', 'STATUS_CONFLICT')
    project.status = 'pending'
  } else if (action === 'approve') {
    if (!isStaff(user)) fail(403, '无权审核项目', 'FORBIDDEN')
    if (project.status !== 'pending') fail(409, '当前状态不能审核', 'STATUS_CONFLICT')
    project.status = 'published'
    project.visibility = 'public'
  } else if (action === 'reject') {
    if (!isStaff(user)) fail(403, '无权审核项目', 'FORBIDDEN')
    if (project.status !== 'pending') fail(409, '当前状态不能驳回', 'STATUS_CONFLICT')
    if (!String(comment || '').trim()) fail(400, '驳回必须填写意见', 'VALIDATION_ERROR')
    project.status = 'rejected'
  } else if (action === 'archive') {
    if (!isStaff(user)) fail(403, '无权归档项目', 'FORBIDDEN')
    if (project.status !== 'published') fail(409, '只有已发布项目可以归档', 'STATUS_CONFLICT')
    project.status = 'archived'
    project.archived_at = dateOffset(0)
  } else if (action === 'restore') {
    if (!isStaff(user)) fail(403, '无权恢复项目', 'FORBIDDEN')
    if (project.status !== 'archived') fail(409, '只有已归档项目可以恢复', 'STATUS_CONFLICT')
    project.status = 'published'
    project.archived_at = null
  } else if (action === 'delete') {
    if (!canManageProject(user, project)) fail(403, '无权删除项目', 'FORBIDDEN')
    project.status = 'draft'
  } else {
    fail(400, '非法操作', 'INVALID_ACTION')
  }
  project.updated_at = dateOffset(0)
  state.auditLogs.unshift({ id: Date.now(), created_at: project.updated_at, username: user.username, action, target: project.title, ip: '127.0.0.1' })
  return { project: { ...project } }
}

function formValue(form, key) {
  if (!form) return ''
  if (typeof form.get === 'function') return form.get(key) || ''
  return form[key] ?? ''
}

function projectFromForm(form, existing = null) {
  const regionId = Number(formValue(form, 'region_id')) || existing?.region_id || null
  const categoryId = Number(formValue(form, 'category_id')) || existing?.category_id || null
  const region = state.taxonomy.regions.find((item) => item.id === regionId)
  const category = state.taxonomy.categories.find((item) => item.id === categoryId)
  const title = formValue(form, 'title') || existing?.title || ''
  if (!title) fail(400, '请填写项目名称', 'VALIDATION_ERROR')
  const tags =
    typeof form?.getAll === 'function'
      ? form.getAll('tags').filter(Boolean)
      : Array.isArray(form?.tags)
        ? form.tags
        : existing?.tags || []
  return {
    ...(existing || {}),
    title,
    summary: formValue(form, 'summary') || existing?.summary || '',
    description: formValue(form, 'content') || existing?.description || '',
    region_id: regionId,
    region: region?.name || existing?.region || '',
    province: region?.name || existing?.province || '',
    category_id: categoryId,
    category: category?.name || existing?.category || '',
    level: formValue(form, 'level') || existing?.level || '国家级',
    visibility: formValue(form, 'visibility') || existing?.visibility || 'public',
    protection_unit: formValue(form, 'protection_unit') || existing?.protection_unit || '',
    source_url: formValue(form, 'source_url') || existing?.source_url || '',
    tags,
    updated_at: dateOffset(0)
  }
}

function dashboardData() {
  const user = requireLogin()
  const visible = state.projects.filter((item) => (user.role === 'manager' ? item.owner?.username === user.username : true))
  const counts = visible.reduce(
    (acc, item) => {
      acc.total += 1
      acc[item.status] = (acc[item.status] || 0) + 1
      return acc
    },
    { total: 0 }
  )
  const recent = visible
    .slice()
    .sort((a, b) => String(b.updated_at).localeCompare(String(a.updated_at)))
    .slice(0, 6)
  return {
    counts,
    status_stats: ['draft', 'pending', 'published', 'rejected', 'archived'].map((status) => ({
      status,
      count: counts[status] || 0
    })),
    recent,
    todos: [
      { label: '待审核项目', count: counts.pending || 0, to: '/admin/review' },
      { label: '归档修改申请', count: state.editRequests.filter((item) => item.status === 'pending').length, to: '/admin/archive' },
      { label: '待审批认证', count: state.certifications.filter((item) => item.status === 'pending').length, to: '/admin/certifications' }
    ],
    activities: state.auditLogs.slice(0, 6)
  }
}

function aiAnswer(question) {
  const q = String(question || '').trim()
  if (!q) fail(400, '请输入问题', 'VALIDATION_ERROR')
  const find = (keyword) => state.projects.find((item) => item.title.includes(keyword))
  const sources = []
  let answer = `根据平台公开项目资料，与“${q}”相关的条目可在项目库中按地区与门类检索。当前资料不足以给出更具体的结论，建议缩小地区或门类范围后再试。`
  let mode = 'keyword'
  if (q.includes('刺绣')) {
    mode = 'rag'
    const a = find('苗族刺绣') || state.projects[0]
    const b = find('水族马尾绣') || state.projects[1]
    sources.push({ project_id: a.id, title: a.title, category: a.category })
    if (b) sources.push({ project_id: b.id, title: b.title, category: b.category })
    answer = `与苗族刺绣相关的公开项目主要有：\n1. ${a.title}（${a.region}，${a.category}）。\n2. ${b ? `${b.title}（${b.region}，${b.category}）。` : '水族马尾绣。'}\n以上信息来自平台公开项目资料。`
  } else if (q.includes('音乐') || q.includes('侗族大歌')) {
    mode = 'rag'
    const a = find('侗族大歌') || state.projects[2]
    sources.push({ project_id: a.id, title: a.title, category: a.category })
    answer = `贵州省收录的传统音乐类公开项目包括侗族大歌、苗族飞歌、布依族八音坐唱等。其中《${a.title}》是多声部、无指挥、无伴奏的民间合唱。`
  } else if (q.includes('比较') || q.includes('区别')) {
    mode = 'rag'
    const a = find('苗族刺绣') || state.projects[0]
    const b = find('侗族大歌') || state.projects[2]
    sources.push({ project_id: a.id, title: a.title, category: a.category })
    sources.push({ project_id: b.id, title: b.title, category: b.category })
    answer = `${a.title}属于${a.category}，核心在纹样与针法；${b.title}属于${b.category}，核心在多声部合唱与口传心授。`
  } else if (q.includes('戏剧') || q.includes('推荐')) {
    mode = 'rag'
    const rows = state.projects.filter((item) => item.category === '传统戏剧').slice(0, 3)
    rows.forEach((item) => sources.push({ project_id: item.id, title: item.title, category: item.category }))
    answer = `推荐 ${rows.length} 个传统戏剧类公开项目：${rows.map((item) => `${item.title}（${item.region}）`).join('、')}。`
  } else if (q.includes('天气')) {
    mode = 'reject'
    answer = '该问题超出平台知识库范围。我只能回答与非遗项目相关的问题。'
  }
  return { answer, mode, sources, remaining: state.chat.remaining }
}

export async function mockRequest({ method = 'get', url = '', data, params = {}, responseType }) {
  await init()
  const verb = String(method).toLowerCase()
  const path = url.split('?')[0]

  if (path === '/csrf' && verb === 'get') return ok({ csrf_token: 'mock-csrf-token' })
  if (path === '/healthz' && verb === 'get') return ok({ status: 'ok', db: 'ok', ai: 'ok' })

  if (path === '/auth/login' && verb === 'post') {
    const username = String(data?.username || '').trim()
    const password = String(data?.password || '')
    const user = state.users.find((item) => item.username === username)
    if (!user) fail(401, '用户名或密码错误', 'INVALID_CREDENTIALS')
    if (user.status !== 'active') fail(403, '账号已禁用，请联系管理员', 'ACCOUNT_DISABLED')
    if (password !== (user.password || '123456')) fail(401, '用户名或密码错误', 'INVALID_CREDENTIALS')
    state.session = user
    localStorage.setItem(SESSION_KEY, JSON.stringify({ username: user.username }))
    return ok({ user, redirect: user.role === 'manager' ? '/admin/projects' : user.role === 'user' ? '/' : '/admin/dashboard' })
  }

  if (path === '/auth/register' && verb === 'post') {
    const username = String(data?.username || '').trim()
    const role = data?.role === 'manager' ? 'manager' : 'user'
    if (!username || !data?.password) fail(400, '请填写用户名和密码', 'VALIDATION_ERROR')
    if (state.users.some((item) => item.username === username)) fail(409, '用户名已存在', 'USERNAME_EXISTS')
    const user = {
      id: state.seq.user++,
      username,
      password: data.password,
      real_name: data.real_name || username,
      role,
      status: 'active',
      phone: data.phone || '',
      email: data.email || '',
      created_at: dateOffset(0),
      updated_at: dateOffset(0)
    }
    state.users.push(user)
    return ok({ user: { ...user, password: undefined } })
  }

  if (path === '/auth/logout' && verb === 'post') {
    state.session = null
    localStorage.removeItem(SESSION_KEY)
    return ok({ redirect: '/' })
  }

  if (path === '/me' && verb === 'get') {
    const user = requireLogin()
    return ok({ user, ai_remaining: state.chat.remaining })
  }

  if (path === '/me' && verb === 'post') {
    const user = requireLogin()
    if (data?.action === 'password') {
      if (!data.old_password || !data.new_password) fail(400, '请填写原密码与新密码', 'VALIDATION_ERROR')
      if (String(data.new_password).length < 8) fail(400, '新密码至少 8 位', 'VALIDATION_ERROR')
      if (data.old_password !== (user.password || '123456')) fail(401, '原密码错误', 'INVALID_PASSWORD')
      user.password = data.new_password
      return ok({ message: '密码已更新' })
    }
    if (data?.action === 'deactivate') fail(403, '当前角色不能注销账号', 'FORBIDDEN')
    Object.assign(user, {
      real_name: data.real_name || user.real_name,
      email: data.email || user.email,
      phone: data.phone || user.phone,
      organization: data.organization || user.organization
    })
    return ok({ user })
  }

  if (path === '/stats' && verb === 'get') {
    return ok({
      ...state.stats,
      latest: sortProjects(state.projects.filter((item) => item.status === 'published' && item.visibility === 'public'), 'updated_at', 'desc').slice(0, 9)
    })
  }

  if (path === '/taxonomy' && verb === 'get') return ok(state.taxonomy)
  if (path === '/projects' && verb === 'get') return ok(projectList(params))

  const projectDetailMatch = path.match(/^\/projects\/(\d+)$/)
  if (projectDetailMatch && verb === 'get') return ok(projectDetail(projectDetailMatch[1]))

  if (path === '/projects/new' && verb === 'post') {
    const user = requireLogin()
    if (!['manager', 'admin', 'sysadmin'].includes(user.role)) fail(403, '无权创建项目', 'FORBIDDEN')
    const base = projectFromForm(data)
    const shouldPublish = ['1', 'true', 'on'].includes(String(formValue(data, 'publish')))
    const project = {
      id: ++state.seq.project,
      cover: '',
      owner: { username: user.username, name: user.real_name || user.username },
      status: user.role === 'manager' || !shouldPublish ? 'draft' : 'published',
      views: 0,
      created_at: dateOffset(0),
      updated_at: dateOffset(0),
      archived_at: null,
      tags: [],
      media: [],
      ...base
    }
    state.projects.unshift(project)
    return ok({ project })
  }

  const editMatch = path.match(/^\/projects\/(\d+)\/edit$/)
  if (editMatch && verb === 'post') {
    const user = requireLogin()
    const project = state.projects.find((item) => item.id === Number(editMatch[1]))
    if (!project) fail(404, '项目不存在', 'NOT_FOUND')
    if (!canManageProject(user, project)) fail(403, '无权编辑该项目', 'FORBIDDEN')
    Object.assign(project, projectFromForm(data, project))
    return ok({ project })
  }

  const statusMatch = path.match(/^\/projects\/(\d+)\/status$/)
  if (statusMatch && verb === 'post') return ok(applyProjectStatus(statusMatch[1], data?.action, data?.comment))

  if (path === '/admin/dashboard' && verb === 'get') return ok(dashboardData())

  if (path === '/admin/users' && verb === 'get') {
    const user = requireRole('admin', 'sysadmin')
    let items = state.users.slice()
    if (user.role !== 'sysadmin') items = items.filter((item) => item.role !== 'sysadmin')
    if (params.q) {
      const q = String(params.q).toLowerCase()
      items = items.filter((item) => `${item.username}${item.real_name}`.toLowerCase().includes(q))
    }
    if (params.role) items = items.filter((item) => item.role === params.role)
    if (params.status) items = items.filter((item) => item.status === params.status)
    return ok(paginate(items, params))
  }

  if (path === '/admin/users' && verb === 'post') {
    const current = requireRole('admin', 'sysadmin')
    const role = data?.role || 'user'
    if (role === 'sysadmin') fail(403, '不能创建系统管理员', 'FORBIDDEN')
    if (role === 'admin' && current.role !== 'sysadmin') fail(403, '只有系统管理员可以创建管理员', 'FORBIDDEN')
    if (state.users.some((item) => item.username === data.username)) fail(409, '用户名已存在', 'USERNAME_EXISTS')
    const user = {
      id: state.seq.user++,
      username: data.username,
      real_name: data.real_name || data.username,
      role,
      status: 'active',
      phone: data.phone || '',
      email: data.email || '',
      password: data.password || '123456',
      created_at: dateOffset(0),
      updated_at: dateOffset(0)
    }
    state.users.push(user)
    return ok({ user })
  }

  const userMatch = path.match(/^\/admin\/users\/(\d+)$/)
  if (userMatch && verb === 'post') {
    const current = requireRole('admin', 'sysadmin')
    const target = state.users.find((item) => item.id === Number(userMatch[1]))
    if (!target) fail(404, '用户不存在', 'NOT_FOUND')
    if (target.role === 'sysadmin' && current.role !== 'sysadmin') fail(403, '无权修改系统管理员', 'FORBIDDEN')
    Object.assign(target, {
      real_name: data.real_name || target.real_name,
      phone: data.phone || target.phone,
      email: data.email || target.email,
      status: data.status || target.status,
      updated_at: dateOffset(0)
    })
    return ok({ user: target })
  }

  if (path === '/admin/certifications' && verb === 'get') {
    requireRole('admin', 'sysadmin')
    let items = state.certifications.slice()
    if (params.status) items = items.filter((item) => item.status === params.status)
    return ok(paginate(items, params))
  }

  const certMatch = path.match(/^\/admin\/certifications\/(\d+)$/)
  if (certMatch && verb === 'post') {
    requireRole('admin', 'sysadmin')
    const cert = state.certifications.find((item) => item.id === Number(certMatch[1]))
    if (!cert) fail(404, '认证申请不存在', 'NOT_FOUND')
    if (cert.status !== 'pending') fail(409, '该申请已处理', 'STATUS_CONFLICT')
    if (!['approve', 'reject'].includes(data?.action)) fail(400, '非法操作', 'INVALID_ACTION')
    cert.status = data.action === 'approve' ? 'approved' : 'rejected'
    cert.comment = data.comment || ''
    return ok({ certification: cert })
  }

  if (path === '/manager/certifications' && verb === 'get') {
    const user = requireRole('manager')
    return ok(paginate(state.certifications.filter((item) => item.username === user.username), params))
  }

  if (path === '/admin/taxonomy' && verb === 'get') {
    requireRole('admin', 'sysadmin')
    return ok(state.taxonomy)
  }

  if (path === '/admin/taxonomy' && verb === 'post') {
    requireRole('admin', 'sysadmin')
    const store = data?.type === 'category' ? state.taxonomy.categories : data?.type === 'tag' ? state.taxonomy.tags : state.taxonomy.regions
    const row = store.find((item) => item.id === Number(data?.id))
    if (data?.action === 'delete') {
      if (!row) fail(404, '分类不存在', 'NOT_FOUND')
      if ((row.project_count || 0) > 0) fail(409, '该分类已被项目引用，不能删除', 'IN_USE')
      store.splice(store.indexOf(row), 1)
      return ok({ message: '分类已删除' })
    }
    if (data?.action === 'create') {
      store.push({ id: Date.now(), name: data.name, code: data.code || '', project_count: 0, sort_order: 99 })
      return ok({ message: '分类已创建' })
    }
    if (data?.action === 'update') {
      if (!row) fail(404, '分类不存在', 'NOT_FOUND')
      Object.assign(row, { name: data.name || row.name, code: data.code || row.code, sort_order: Number(data.sort_order) || row.sort_order })
      return ok({ message: '分类已更新' })
    }
    fail(400, '非法操作', 'INVALID_ACTION')
  }

  if (path === '/admin/edit-requests' && verb === 'get') {
    requireRole('admin', 'sysadmin')
    return ok(paginate(state.editRequests, params))
  }

  const editRequestMatch = path.match(/^\/admin\/edit-requests\/(\d+)$/)
  if (editRequestMatch && verb === 'post') {
    requireRole('admin', 'sysadmin')
    const request = state.editRequests.find((item) => item.id === Number(editRequestMatch[1]))
    if (!request) fail(404, '申请不存在', 'NOT_FOUND')
    request.status = data.action === 'approve' ? 'approved' : 'rejected'
    return ok({ request })
  }

  if (path === '/ai/quota' && verb === 'get') {
    requireLogin()
    return ok({ remaining: state.chat.remaining, limit: 15 })
  }

  if (path === '/ai/chat' && verb === 'post') {
    requireLogin()
    if (state.chat.date !== today()) {
      state.chat.date = today()
      state.chat.remaining = 15
    }
    if (state.chat.remaining <= 0) fail(429, '今日提问次数已用完', 'RATE_LIMITED')
    const result = aiAnswer(data?.question)
    state.chat.remaining -= 1
    result.remaining = state.chat.remaining
    state.chatLogs.unshift({ id: Date.now(), question: data.question, mode: result.mode, remaining: result.remaining, created_at: dateOffset(0), user: state.session.username })
    return ok(result)
  }

  if (path === '/admin/ai/logs' && verb === 'get') {
    requireRole('admin', 'sysadmin')
    return ok(paginate(state.chatLogs, params))
  }

  if (path === '/admin/ai/rebuild' && verb === 'post') {
    requireRole('sysadmin')
    return ok({ projects: state.projects.filter((item) => item.status === 'published').length, chunks: 386 })
  }

  if (path === '/admin/ops' && verb === 'get') {
    requireRole('sysadmin')
    return ok({
      stats: { uptime: '12 天 6 小时', db_size: '1.4 MB', requests_today: 386, error_rate: '0.2%' },
      info: { framework: 'Flask 3.x', python: '3.12', database: 'SQLite 3 · WAL', deploy: 'Waitress · 127.0.0.1:8000', embedding: '未接入', model: '未接入', tables: 14, backup: '每日 03:00 · 保留 7 份' },
      logs: state.auditLogs
    })
  }

  if (path === '/admin/backup' && (verb === 'get' || verb === 'post')) {
    requireRole('sysadmin')
    return new Blob(['mock backup: database + uploads'], { type: 'application/zip' })
  }

  fail(404, `接口暂未实现：${verb.toUpperCase()} ${path}`, 'NOT_IMPLEMENTED')
}