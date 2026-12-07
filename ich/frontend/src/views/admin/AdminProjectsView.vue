<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import StatusTag from '@/components/StatusTag.vue'
import PaginationBar from '@/components/PaginationBar.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { dashboardApi, projectsApi, statsApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { PAGE_SIZE, STATUS_OPTIONS } from '@/utils/constants'
import { formatNumber } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const loading = ref(true)
const items = ref([])
const total = ref(0)
const selected = ref([])
const stats = ref(null)
const dashboard = ref(null)
const categories = ref([])

const filters = reactive({
  q: '',
  status: '',
  category: '',
  page: 1
})

const scope = computed(() => (auth.role === 'manager' ? 'mine' : 'all'))
const isAdmin = computed(() => ['sysadmin', 'admin'].includes(auth.role))

function readQuery() {
  filters.q = String(route.query.q || '')
  filters.status = String(route.query.status || '')
  filters.category = String(route.query.category || '')
  filters.page = Math.max(1, Number(route.query.page || 1))
}

async function load() {
  loading.value = true
  try {
    const data = await projectsApi.list({
      scope: scope.value,
      q: filters.q || undefined,
      status: filters.status || undefined,
      category: filters.category || undefined,
      page: filters.page,
      per_page: PAGE_SIZE,
      sort: 'updated_at',
      order: 'desc'
    })
    items.value = data.items || []
    total.value = data.total || 0
  } catch (error) {
    items.value = []
    total.value = 0
    ElMessage.error(error.message || '项目列表加载失败')
  } finally {
    loading.value = false
  }
}

function pushQuery(overrides = {}) {
  const next = {
    ...(filters.q ? { q: filters.q } : {}),
    ...(filters.status ? { status: filters.status } : {}),
    ...(filters.category ? { category: filters.category } : {}),
    page: filters.page,
    ...overrides
  }
  Object.keys(next).forEach((key) => {
    if (next[key] === '' || next[key] == null) delete next[key]
  })
  router.replace({ path: '/admin/projects', query: next })
}

function applyFilters() {
  pushQuery({ page: 1 })
}

function resetFilters() {
  filters.q = ''
  filters.status = ''
  filters.category = ''
  filters.page = 1
  router.replace({ path: '/admin/projects' })
}

function changePage(page) {
  filters.page = page
  pushQuery({ page })
}

function onSelectionChange(rows) {
  selected.value = rows
}

function canEdit(row) {
  if (row.status === 'archived') return false
  if (isAdmin.value) return true
  return row.owner?.username === auth.user?.username
}

function availableActions(row) {
  const actions = []
  if (canEdit(row)) actions.push({ key: 'edit', label: '编辑' })
  if (['draft', 'rejected'].includes(row.status) && canEdit(row)) actions.push({ key: 'submit', label: '提交审核' })
  if (isAdmin.value && row.status === 'pending') {
    actions.push({ key: 'approve', label: '通过' })
    actions.push({ key: 'reject', label: '驳回' })
  }
  if (isAdmin.value && row.status === 'published') actions.push({ key: 'archive', label: '归档' })
  if (isAdmin.value && row.status === 'archived') actions.push({ key: 'restore', label: '恢复' })
  return actions
}

async function handleAction(row, action) {
  if (action.key === 'edit') {
    router.push(`/admin/projects/${row.id}/edit`)
    return
  }
  let comment = ''
  if (action.key === 'reject') {
    try {
      const result = await ElMessageBox.prompt('请填写驳回意见，项目管理者会看到这段说明。', '驳回项目', {
        inputPlaceholder: '例如：封面缺失、保护单位信息不完整',
        inputValidator: (value) => Boolean(String(value || '').trim()) || '驳回必须填写意见',
        confirmButtonText: '确认驳回',
        cancelButtonText: '取消'
      })
      comment = result.value
    } catch {
      return
    }
  } else if (action.key === 'archive') {
    try {
      const result = await ElMessageBox.prompt('归档后项目只读，管理者需提交修改申请。可填写归档原因。', '归档项目', {
        inputPlaceholder: '例如：项目资料需重新核对，暂时归档',
        confirmButtonText: '确认归档',
        cancelButtonText: '取消'
      })
      comment = result.value || ''
    } catch {
      return
    }
  } else {
    try {
      await ElMessageBox.confirm(`确认对「${row.title}」执行“${action.label}”？`, '操作确认', {
        type: 'warning',
        confirmButtonText: '确认',
        cancelButtonText: '取消'
      })
    } catch {
      return
    }
  }

  try {
    await projectsApi.status(row.id, action.key, comment)
    ElMessage.success(`${action.label}成功`)
    await load()
    refreshDashboard()
  } catch (error) {
    ElMessage.error(error.message || '操作失败')
  }
}

async function refreshDashboard() {
  try {
    dashboard.value = await dashboardApi.get()
  } catch {
    // 统计失败不阻塞列表
  }
}

async function batchArchive() {
  const rows = selected.value.filter((row) => row.status === 'published')
  if (!rows.length) {
    ElMessage.warning('请选择已发布项目')
    return
  }
  try {
    await ElMessageBox.confirm(`确认归档选中的 ${rows.length} 个已发布项目？`, '批量归档', {
      type: 'warning'
    })
  } catch {
    return
  }
  const results = await Promise.allSettled(rows.map((row) => projectsApi.status(row.id, 'archive', '批量归档')))
  const success = results.filter((item) => item.status === 'fulfilled').length
  ElMessage.success(`已归档 ${success} 个项目${success < rows.length ? '，部分失败请重试' : ''}`)
  await load()
  refreshDashboard()
}

watch(
  () => route.query,
  () => {
    readQuery()
    load()
  },
  { immediate: true, deep: true }
)

onMounted(async () => {
  refreshDashboard()
  try {
    const data = await statsApi.get()
    stats.value = data
    categories.value = data.category_stats || []
  } catch {
    stats.value = null
  }
})
</script>

<template>
  <div>
    <PageHeader title="项目库" description="管理项目全生命周期：草稿、待审核、发布、驳回与归档。">
      <template #actions>
        <el-button @click="router.push('/admin/review')" v-if="isAdmin">
          <AppIcon name="review" :size="16" /> 审核工作台
        </el-button>
        <el-button type="primary" @click="router.push('/admin/projects/new')">
          <AppIcon name="plus" :size="16" /> 新建项目
        </el-button>
      </template>
    </PageHeader>

    <div class="stat-grid">
      <StatCard label="项目总数" :value="formatNumber(dashboard?.counts?.total)" suffix="个" icon="folder" tone="primary" />
      <StatCard label="已发布" :value="formatNumber(dashboard?.counts?.published)" suffix="个" icon="check" tone="success" />
      <StatCard label="待审核" :value="formatNumber(dashboard?.counts?.pending)" suffix="个" icon="timer" tone="warning" />
      <StatCard label="已归档" :value="formatNumber(dashboard?.counts?.archived)" suffix="个" icon="archive" tone="danger" />
    </div>

    <el-card class="filter-card" shadow="never">
      <div class="filter-grid">
        <el-input v-model="filters.q" placeholder="项目名称、摘要、项目 ID" clearable @keyup.enter="applyFilters">
          <template #prefix><AppIcon name="search" :size="16" /></template>
        </el-input>
        <el-select v-model="filters.status" placeholder="全部状态" clearable>
          <el-option v-for="item in STATUS_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-select v-model="filters.category" placeholder="全部门类" clearable>
          <el-option v-for="item in categories" :key="item.name" :label="item.name" :value="item.name" />
        </el-select>
        <el-button type="primary" @click="applyFilters">查询</el-button>
        <el-button @click="resetFilters">重置</el-button>
      </div>
    </el-card>

    <el-card shadow="never" class="table-card">
      <div class="table-head">
        <div>
          <strong>项目列表</strong>
          <span>共 {{ formatNumber(total) }} 条</span>
        </div>
        <div v-if="selected.length" class="batch-bar">
          <span>已选 {{ selected.length }} 项</span>
          <el-button v-if="isAdmin" size="small" @click="batchArchive">批量归档</el-button>
        </div>
      </div>

      <el-table
        v-loading="loading"
        :data="items"
        row-key="id"
        @selection-change="onSelectionChange"
      >
        <el-table-column type="selection" width="46" />
        <el-table-column label="项目" min-width="220">
          <template #default="{ row }">
            <button class="table-title" type="button" @click="router.push(`/projects/${row.id}`)">{{ row.title }}</button>
            <div class="table-sub">ID {{ row.id }} · {{ row.region }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="门类" width="110" />
        <el-table-column prop="level" label="级别" width="90" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }"><StatusTag :status="row.status" /></template>
        </el-table-column>
        <el-table-column label="负责人" width="110">
          <template #default="{ row }">{{ row.owner?.name || row.owner?.username || '—' }}</template>
        </el-table-column>
        <el-table-column label="浏览" width="90" align="right">
          <template #default="{ row }">{{ formatNumber(row.views) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <div class="table-actions">
              <el-button
                v-for="action in availableActions(row)"
                :key="action.key"
                link
                :type="action.key === 'reject' ? 'danger' : action.key === 'approve' ? 'success' : 'primary'"
                @click="handleAction(row, action)"
              >
                {{ action.label }}
              </el-button>
              <span v-if="!availableActions(row).length" class="text-muted text-sm">—</span>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <EmptyState v-if="!loading && !items.length" description="暂无项目" />
      <PaginationBar :total="total" :page="filters.page" :per-page="PAGE_SIZE" @update:page="changePage" />
    </el-card>
  </div>
</template>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.filter-card {
  margin-bottom: 16px;
}

.filter-card :deep(.el-card__body) {
  padding: 14px 16px;
}

.filter-grid {
  display: grid;
  grid-template-columns: 1.6fr 160px 160px auto auto;
  gap: 10px;
  align-items: center;
}

.table-card :deep(.el-card__body) {
  padding: 0;
}

.table-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 18px;
  border-bottom: 1px solid #f2f3f5;
}

.table-head strong {
  font-size: 14px;
}

.table-head span {
  color: #909399;
  font-size: 12px;
  margin-left: 8px;
}

.batch-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #409eff;
  font-size: 12px;
}

.batch-bar span {
  margin-left: 0;
  color: #409eff;
}

.table-title {
  border: 0;
  background: transparent;
  padding: 0;
  color: #303133;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  text-align: left;
}

.table-title:hover {
  color: #409eff;
}

.table-sub {
  color: #909399;
  font-size: 11px;
  margin-top: 2px;
}

.table-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.table-actions :deep(.el-button) {
  margin-left: 0;
}

@media (max-width: 1100px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .filter-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 620px) {
  .stat-grid {
    grid-template-columns: 1fr;
  }

  .filter-grid {
    grid-template-columns: 1fr;
  }

  .table-head {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>