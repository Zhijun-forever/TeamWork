<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import StatusTag from '@/components/StatusTag.vue'
import AppIcon from '@/components/AppIcon.vue'
import EmptyState from '@/components/EmptyState.vue'
import { dashboardApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { STATUS_LABELS, STATUS_TYPES } from '@/utils/constants'
import { formatDate, formatNumber } from '@/utils/format'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(true)
const data = ref(null)

const counts = computed(() => data.value?.counts || {})
const statusRows = computed(() => data.value?.status_stats || [])
const maxStatus = computed(() => Math.max(1, ...statusRows.value.map((item) => item.count)))
const isManager = computed(() => auth.role === 'manager')

onMounted(async () => {
  try {
    data.value = await dashboardApi.get()
  } catch (error) {
    ElMessage.error(error.message || '工作台数据加载失败')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="dashboard-page">
    <PageHeader
      :title="`欢迎回来，${auth.displayName || '用户'}`"
      :description="isManager ? '这里汇总你负责的项目、待办与最近动态。' : '这里汇总平台项目、待办与最近动态。'"
    >
      <template #actions>
        <el-button v-if="!isManager" @click="router.push('/admin/review')">
          <AppIcon name="review" :size="16" /> 去审核
        </el-button>
        <el-button type="primary" @click="router.push('/admin/projects/new')">
          <AppIcon name="plus" :size="16" /> 新建项目
        </el-button>
      </template>
    </PageHeader>

    <el-skeleton v-if="loading" :rows="10" animated />

    <template v-else-if="data">
      <div class="stat-grid">
        <StatCard label="项目总数" :value="formatNumber(counts.total)" suffix="个" icon="folder" tone="primary" />
        <StatCard label="已发布" :value="formatNumber(counts.published)" suffix="个" icon="check" tone="success" />
        <StatCard label="待审核" :value="formatNumber(counts.pending)" suffix="个" icon="timer" tone="warning" />
        <StatCard label="已归档" :value="formatNumber(counts.archived)" suffix="个" icon="archive" tone="danger" />
      </div>

      <div class="dashboard-grid">
        <el-card shadow="never" class="dashboard-card">
          <div class="card-head">
            <div>
              <h2>最近项目</h2>
              <p>按最近更新时间排序</p>
            </div>
            <router-link to="/admin/projects">查看全部 <AppIcon name="arrowRight" :size="14" /></router-link>
          </div>
          <el-table v-if="data.recent?.length" :data="data.recent" style="width: 100%">
            <el-table-column prop="title" label="项目" min-width="180">
              <template #default="{ row }">
                <button class="table-link" type="button" @click="router.push(`/admin/projects/${row.id}/edit`)">
                  {{ row.title }}
                </button>
                <div class="table-sub">{{ row.region }}</div>
              </template>
            </el-table-column>
            <el-table-column prop="category" label="门类" width="110" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }"><StatusTag :status="row.status" /></template>
            </el-table-column>
            <el-table-column label="更新时间" width="120">
              <template #default="{ row }">{{ formatDate(row.updated_at) }}</template>
            </el-table-column>
          </el-table>
          <EmptyState v-else description="暂无项目" />
        </el-card>

        <div class="dashboard-side">
          <el-card shadow="never" class="dashboard-card">
            <div class="card-head">
              <div>
                <h2>待办事项</h2>
                <p>需要你处理的工作</p>
              </div>
            </div>
            <div class="todo-list">
              <button
                v-for="todo in data.todos"
                :key="todo.label"
                type="button"
                class="todo-item"
                @click="router.push(todo.to)"
              >
                <span class="todo-item__label">{{ todo.label }}</span>
                <span class="todo-item__count" :class="{ 'is-zero': !todo.count }">{{ todo.count }}</span>
              </button>
            </div>
          </el-card>

          <el-card shadow="never" class="dashboard-card">
            <div class="card-head">
              <div>
                <h2>状态分布</h2>
                <p>当前可见项目</p>
              </div>
            </div>
            <div class="status-bars">
              <div v-for="row in statusRows" :key="row.status" class="status-bar">
                <span class="status-bar__label">{{ STATUS_LABELS[row.status] }}</span>
                <div class="status-bar__track">
                  <span
                    class="status-bar__fill"
                    :class="`status-bar__fill--${STATUS_TYPES[row.status]}`"
                    :style="{ width: `${Math.max(4, (row.count / maxStatus) * 100)}%` }"
                  ></span>
                </div>
                <span class="status-bar__count">{{ row.count }}</span>
              </div>
            </div>
          </el-card>
        </div>
      </div>

      <el-card shadow="never" class="dashboard-card activity-card">
        <div class="card-head">
          <div>
            <h2>最近动态</h2>
            <p>关键操作审计记录</p>
          </div>
        </div>
        <div class="activity-list">
          <div v-for="item in data.activities" :key="item.id" class="activity-item">
            <span class="activity-item__dot"></span>
            <div class="activity-item__body">
              <div>
                <strong>{{ item.username }}</strong>
                <span>{{ item.action }}</span>
                <em>{{ item.target }}</em>
              </div>
              <small>{{ item.created_at }} · {{ item.ip }}</small>
            </div>
          </div>
        </div>
      </el-card>
    </template>
  </div>
</template>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(300px, 0.8fr);
  gap: 16px;
  margin-top: 16px;
  align-items: start;
}

.dashboard-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dashboard-card :deep(.el-card__body) {
  padding: 18px 20px;
}

.card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.card-head h2 {
  font-size: 16px;
}

.card-head p {
  color: #909399;
  font-size: 12px;
  margin-top: 2px;
}

.card-head a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.table-link {
  border: 0;
  background: transparent;
  padding: 0;
  color: #303133;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  text-align: left;
}

.table-link:hover {
  color: #409eff;
}

.table-sub {
  color: #909399;
  font-size: 11px;
  margin-top: 2px;
}

.todo-list {
  display: grid;
  gap: 8px;
}

.todo-item {
  border: 1px solid #ebeef5;
  background: #fff;
  border-radius: 8px;
  padding: 11px 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  color: #606266;
  font-size: 13px;
}

.todo-item:hover {
  border-color: #c6e2ff;
  color: #409eff;
}

.todo-item__count {
  min-width: 26px;
  padding: 1px 7px;
  border-radius: 999px;
  background: #fdf6ec;
  color: #e6a23c;
  font-size: 12px;
  text-align: center;
}

.todo-item__count.is-zero {
  background: #f5f7fa;
  color: #a8abb2;
}

.status-bars {
  display: grid;
  gap: 10px;
}

.status-bar {
  display: grid;
  grid-template-columns: 62px 1fr 34px;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #606266;
}

.status-bar__track {
  height: 7px;
  background: #f2f3f5;
  border-radius: 999px;
  overflow: hidden;
}

.status-bar__fill {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: #409eff;
}

.status-bar__fill--success {
  background: #67c23a;
}

.status-bar__fill--warning {
  background: #e6a23c;
}

.status-bar__fill--danger {
  background: #f56c6c;
}

.status-bar__fill--info {
  background: #909399;
}

.status-bar__count {
  text-align: right;
  color: #303133;
}

.activity-card {
  margin-top: 16px;
}

.activity-list {
  display: grid;
  gap: 12px;
}

.activity-item {
  display: flex;
  gap: 10px;
}

.activity-item__dot {
  width: 7px;
  height: 7px;
  margin-top: 7px;
  border-radius: 50%;
  background: #409eff;
  flex-shrink: 0;
}

.activity-item__body {
  flex: 1;
  min-width: 0;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 12px;
  color: #606266;
}

.activity-item__body strong {
  color: #303133;
  margin-right: 4px;
}

.activity-item__body em {
  font-style: normal;
  color: #409eff;
  margin-left: 4px;
}

.activity-item__body small {
  color: #a8abb2;
  white-space: nowrap;
}

@media (max-width: 1100px) {
  .dashboard-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .activity-item__body {
    flex-direction: column;
    gap: 2px;
  }
}

@media (max-width: 520px) {
  .stat-grid {
    grid-template-columns: 1fr;
  }
}
</style>