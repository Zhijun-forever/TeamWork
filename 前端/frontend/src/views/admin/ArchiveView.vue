<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { editRequestsApi, projectsApi } from '@/api'
import { formatDate } from '@/utils/format'

const router = useRouter()
const activeTab = ref('projects')
const loading = ref(true)
const projects = ref([])
const requests = ref([])
const requestLoading = ref(true)

async function loadProjects() {
  loading.value = true
  try {
    const data = await projectsApi.list({
      scope: 'all',
      status: 'archived',
      page: 1,
      per_page: 50,
      sort: 'archived_at',
      order: 'desc'
    })
    projects.value = data.items || []
  } catch (error) {
    ElMessage.error(error.message || '归档列表加载失败')
  } finally {
    loading.value = false
  }
}

async function loadRequests() {
  requestLoading.value = true
  try {
    const data = await editRequestsApi.list({ page: 1, per_page: 50 })
    requests.value = data.items || []
  } catch (error) {
    ElMessage.error(error.message || '修改申请加载失败')
  } finally {
    requestLoading.value = false
  }
}

async function restore(row) {
  try {
    await ElMessageBox.confirm(`确认恢复「${row.title}」为已发布状态？`, '恢复项目', {
      type: 'warning',
      confirmButtonText: '确认恢复',
      cancelButtonText: '取消'
    })
  } catch {
    return
  }
  try {
    await projectsApi.status(row.id, 'restore')
    ElMessage.success('项目已恢复为已发布')
    await loadProjects()
  } catch (error) {
    ElMessage.error(error.message || '恢复失败')
  }
}

async function reviewRequest(row, action) {
  try {
    await ElMessageBox.confirm(
      `确认${action === 'approve' ? '同意' : '拒绝'}「${row.project_title}」的归档修改申请？`,
      action === 'approve' ? '同意修改申请' : '拒绝修改申请',
      { type: action === 'approve' ? 'success' : 'warning' }
    )
  } catch {
    return
  }
  try {
    await editRequestsApi.review(row.id, action, action === 'approve' ? '同意恢复编辑权限' : '材料不足')
    ElMessage.success('申请已处理')
    await loadRequests()
  } catch (error) {
    ElMessage.error(error.message || '处理失败')
  }
}

onMounted(() => {
  loadProjects()
  loadRequests()
})
</script>

<template>
  <div>
    <PageHeader title="归档管理" description="归档项目只读；管理员可恢复项目，或审批管理者的修改申请。" />

    <el-alert
      type="warning"
      :closable="false"
      show-icon
      title="归档项目默认只读"
      class="mb-16"
    >
      项目管理者需要修改归档项目时，应先提交修改申请；管理员审批通过后才能恢复编辑权限。
    </el-alert>

    <el-card shadow="never">
      <el-tabs v-model="activeTab">
        <el-tab-pane :label="`归档项目（${projects.length}）`" name="projects">
          <el-table v-loading="loading" :data="projects">
            <el-table-column label="项目" min-width="220">
              <template #default="{ row }">
                <button class="table-title" type="button" @click="router.push(`/projects/${row.id}`)">{{ row.title }}</button>
                <div class="table-sub">{{ row.region }} · {{ row.category }}</div>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="100">
              <template #default="{ row }"><StatusTag :status="row.status" /></template>
            </el-table-column>
            <el-table-column label="归档时间" width="120">
              <template #default="{ row }">{{ formatDate(row.archived_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="160">
              <template #default="{ row }">
                <el-button link type="primary" @click="restore(row)">
                  <AppIcon name="refresh" :size="14" /> 恢复
                </el-button>
                <el-button link @click="router.push(`/projects/${row.id}`)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
          <EmptyState v-if="!loading && !projects.length" description="暂无归档项目" />
        </el-tab-pane>

        <el-tab-pane :label="`修改申请（${requests.length}）`" name="requests">
          <el-table v-loading="requestLoading" :data="requests">
            <el-table-column prop="project_title" label="项目" min-width="180" />
            <el-table-column prop="requester_name" label="申请人" width="110" />
            <el-table-column prop="reason" label="申请理由" min-width="260" show-overflow-tooltip />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'pending' ? 'warning' : row.status === 'approved' ? 'success' : 'info'">
                  {{ row.status === 'pending' ? '待审批' : row.status === 'approved' ? '已同意' : '已拒绝' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="申请时间" width="170">
              <template #default="{ row }">{{ row.created_at }}</template>
            </el-table-column>
            <el-table-column label="操作" width="160">
              <template #default="{ row }">
                <template v-if="row.status === 'pending'">
                  <el-button link type="success" @click="reviewRequest(row, 'approve')">同意</el-button>
                  <el-button link type="danger" @click="reviewRequest(row, 'reject')">拒绝</el-button>
                </template>
                <span v-else class="text-muted text-sm">已处理</span>
              </template>
            </el-table-column>
          </el-table>
          <EmptyState v-if="!requestLoading && !requests.length" description="暂无修改申请" />
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<style scoped>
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
</style>