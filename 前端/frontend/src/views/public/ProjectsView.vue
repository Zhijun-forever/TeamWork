<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from '@/components/AppIcon.vue'
import ProjectCard from '@/components/ProjectCard.vue'
import PaginationBar from '@/components/PaginationBar.vue'
import EmptyState from '@/components/EmptyState.vue'
import { projectsApi, statsApi } from '@/api'
import { LEVEL_OPTIONS, PAGE_SIZE } from '@/utils/constants'
import { formatNumber } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const items = ref([])
const total = ref(0)
const stats = ref(null)

const filters = reactive({
  q: '',
  region: '',
  category: '',
  level: '',
  sort: 'updated_at',
  order: 'desc',
  page: 1
})

const regionOptions = computed(() =>
  (stats.value?.provinces || [])
    .filter((item) => item.name !== '全国')
    .map((item) => ({ value: item.name, label: item.name, count: item.project_count }))
)

const categoryOptions = computed(() =>
  (stats.value?.category_stats || []).map((item) => ({
    value: item.name,
    label: item.name,
    count: item.project_count
  }))
)

const activeFilters = computed(() => {
  const rows = []
  if (filters.region) rows.push({ key: 'region', label: `地区：${filters.region}` })
  if (filters.category) rows.push({ key: 'category', label: `门类：${filters.category}` })
  if (filters.level) rows.push({ key: 'level', label: `级别：${filters.level}` })
  if (filters.q) rows.push({ key: 'q', label: `关键词：${filters.q}` })
  return rows
})

function readQuery() {
  filters.q = String(route.query.q || '')
  filters.region = String(route.query.region || '')
  filters.category = String(route.query.category || '')
  filters.level = String(route.query.level || '')
  const sort = String(route.query.sort || 'updated_at')
  filters.sort = ['updated_at', 'views', 'created_at'].includes(sort) ? sort : 'updated_at'
  filters.order = String(route.query.order || 'desc') === 'asc' ? 'asc' : 'desc'
  filters.page = Math.max(1, Number(route.query.page || 1))
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await projectsApi.list({
      q: filters.q || undefined,
      region: filters.region || undefined,
      category: filters.category || undefined,
      level: filters.level || undefined,
      sort: filters.sort,
      order: filters.order,
      page: filters.page,
      per_page: PAGE_SIZE
    })
    items.value = data.items || []
    total.value = data.total || 0
  } catch (err) {
    error.value = err.message || '项目列表加载失败'
    items.value = []
    total.value = 0
    ElMessage.error(error.value)
  } finally {
    loading.value = false
  }
}

function pushQuery(overrides = {}) {
  const next = {
    ...(filters.q ? { q: filters.q } : {}),
    ...(filters.region ? { region: filters.region } : {}),
    ...(filters.category ? { category: filters.category } : {}),
    ...(filters.level ? { level: filters.level } : {}),
    sort: filters.sort,
    order: filters.order,
    page: filters.page,
    ...overrides
  }
  Object.keys(next).forEach((key) => {
    if (next[key] === '' || next[key] == null) delete next[key]
  })
  router.replace({ name: 'projects', query: next })
}

function applyFilters() {
  pushQuery({ page: 1 })
}

function resetFilters() {
  filters.q = ''
  filters.region = ''
  filters.category = ''
  filters.level = ''
  filters.sort = 'updated_at'
  filters.order = 'desc'
  filters.page = 1
  router.replace({ name: 'projects' })
}

function removeFilter(key) {
  filters[key] = ''
  pushQuery({ page: 1 })
}

function changePage(page) {
  filters.page = page
  pushQuery({ page })
}

function changeSort(value) {
  const [sort, order] = value.split('-')
  filters.sort = sort
  filters.order = order
  pushQuery({ page: 1 })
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
  try {
    stats.value = await statsApi.get()
  } catch {
    stats.value = null
  }
})
</script>

<template>
  <div class="page-section">
    <div class="container">
      <div class="page-head">
        <div>
          <h1 class="page-title">项目库</h1>
          <p class="page-subtitle">
            共 {{ formatNumber(total) }} 个符合条件的公开项目，支持按地区、门类、级别与关键词组合检索。
          </p>
        </div>
      </div>

      <el-card class="filter-card" shadow="never">
        <div class="filter-grid">
          <div class="filter-field filter-field--wide">
            <label>关键词</label>
            <el-input v-model="filters.q" placeholder="项目名称、摘要、项目 ID" clearable @keyup.enter="applyFilters">
              <template #prefix><AppIcon name="search" :size="16" /></template>
            </el-input>
          </div>
          <div class="filter-field">
            <label>地区</label>
            <el-select v-model="filters.region" placeholder="全部地区" clearable filterable>
              <el-option v-for="item in regionOptions" :key="item.value" :label="item.label" :value="item.value" />
            </el-select>
          </div>
          <div class="filter-field">
            <label>门类</label>
            <el-select v-model="filters.category" placeholder="全部门类" clearable>
              <el-option v-for="item in categoryOptions" :key="item.value" :label="item.label" :value="item.value" />
            </el-select>
          </div>
          <div class="filter-field">
            <label>级别</label>
            <el-select v-model="filters.level" placeholder="全部级别" clearable>
              <el-option v-for="item in LEVEL_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
            </el-select>
          </div>
          <div class="filter-field">
            <label>排序</label>
            <el-select :model-value="`${filters.sort}-${filters.order}`" @change="changeSort">
              <el-option label="最近更新" value="updated_at-desc" />
              <el-option label="浏览量从高到低" value="views-desc" />
              <el-option label="创建时间从新到旧" value="created_at-desc" />
            </el-select>
          </div>
          <div class="filter-actions">
            <el-button type="primary" @click="applyFilters">
              <AppIcon name="search" :size="16" /> 查询
            </el-button>
            <el-button @click="resetFilters">重置</el-button>
          </div>
        </div>

        <div v-if="activeFilters.length" class="active-filters">
          <span>当前筛选：</span>
          <el-tag
            v-for="item in activeFilters"
            :key="item.key"
            closable
            type="info"
            @close="removeFilter(item.key)"
          >
            {{ item.label }}
          </el-tag>
        </div>
      </el-card>

      <div class="result-bar">
        <span>共 <strong>{{ formatNumber(total) }}</strong> 个项目</span>
        <span v-if="filters.region || filters.category">
          {{ [filters.region, filters.category].filter(Boolean).join(' / ') }}
        </span>
      </div>

      <el-skeleton v-if="loading" :rows="8" animated />

      <template v-else-if="items.length">
        <div class="project-grid">
          <ProjectCard v-for="project in items" :key="project.id" :project="project" />
        </div>
        <PaginationBar :total="total" :page="filters.page" :per-page="PAGE_SIZE" @update:page="changePage" />
      </template>

      <EmptyState v-else :description="error || '没有找到符合条件的项目'">
        <el-button @click="resetFilters">清除筛选条件</el-button>
      </EmptyState>
    </div>
  </div>
</template>

<style scoped>
.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 20px;
}

.filter-card {
  margin-bottom: 18px;
}

.filter-grid {
  display: grid;
  grid-template-columns: 1.5fr repeat(4, minmax(0, 1fr)) auto;
  gap: 14px;
  align-items: end;
}

.filter-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.filter-field label {
  color: #606266;
  font-size: 12px;
  font-weight: 500;
}

.filter-field--wide {
  min-width: 220px;
}

.filter-actions {
  display: flex;
  gap: 8px;
}

.active-filters {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px dashed #ebeef5;
  color: #909399;
  font-size: 12px;
}

.result-bar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  color: #909399;
  font-size: 13px;
  margin: 18px 0;
}

.result-bar strong {
  color: #303133;
}

.project-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

@media (max-width: 1200px) {
  .filter-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .filter-actions {
    grid-column: 1 / -1;
  }
}

@media (max-width: 900px) {
  .project-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 620px) {
  .filter-grid {
    grid-template-columns: 1fr;
  }

  .project-grid {
    grid-template-columns: 1fr;
  }

  .result-bar {
    flex-direction: column;
    gap: 4px;
  }
}
</style>