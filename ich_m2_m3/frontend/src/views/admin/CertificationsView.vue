<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { certificationsApi } from '@/api'
import { CERT_STATUS_LABELS, CERT_STATUS_TYPES } from '@/utils/constants'

const activeTab = ref('pending')
const loading = ref(true)
const items = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const current = ref(null)
const action = ref('approve')
const comment = ref('')
const submitting = ref(false)

const tabs = [
  { value: 'pending', label: '待审批' },
  { value: 'approved', label: '已通过' },
  { value: 'rejected', label: '已驳回' }
]

const currentLabel = computed(() => (action.value === 'approve' ? '通过认证' : '驳回认证'))

async function load() {
  loading.value = true
  try {
    const data = await certificationsApi.list({ status: activeTab.value, page: 1, per_page: 50 })
    items.value = data.items || []
    total.value = data.total || 0
  } catch (error) {
    ElMessage.error(error.message || '认证列表加载失败')
    items.value = []
  } finally {
    loading.value = false
  }
}

function openReview(row, type) {
  current.value = row
  action.value = type
  comment.value = ''
  dialogVisible.value = true
}

async function submitReview() {
  if (action.value === 'reject' && !comment.value.trim()) {
    ElMessage.warning('驳回必须填写说明')
    return
  }
  submitting.value = true
  try {
    await certificationsApi.review(current.value.id, action.value, comment.value.trim())
    ElMessage.success(action.value === 'approve' ? '认证已通过' : '认证申请已驳回')
    dialogVisible.value = false
    await load()
  } catch (error) {
    ElMessage.error(error.message || '审批失败')
  } finally {
    submitting.value = false
  }
}

watch(activeTab, load)

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="项目认证" description="审批项目管理者的项目认证申请；通过后才能编辑对应项目。" />

    <el-card shadow="never">
      <el-tabs v-model="activeTab">
        <el-tab-pane v-for="tab in tabs" :key="tab.value" :label="tab.label" :name="tab.value">
          <el-table v-loading="loading" :data="items">
            <el-table-column label="申请人" min-width="150">
              <template #default="{ row }">
                <strong class="cell-title">{{ row.user_name }}</strong>
                <div class="cell-sub">{{ row.username }}</div>
              </template>
            </el-table-column>
            <el-table-column prop="unit" label="单位" min-width="180" />
            <el-table-column prop="project_title" label="申请项目" min-width="180" />
            <el-table-column label="状态" width="110">
              <template #default="{ row }">
                <el-tag :type="CERT_STATUS_TYPES[row.status]">{{ CERT_STATUS_LABELS[row.status] }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="申请时间" width="170">
              <template #default="{ row }">{{ row.applied_at }}</template>
            </el-table-column>
            <el-table-column prop="comment" label="审批意见" min-width="180" show-overflow-tooltip />
            <el-table-column label="操作" width="170" fixed="right">
              <template #default="{ row }">
                <template v-if="row.status === 'pending'">
                  <el-button link type="success" @click="openReview(row, 'approve')">
                    <AppIcon name="check" :size="14" /> 通过
                  </el-button>
                  <el-button link type="danger" @click="openReview(row, 'reject')">
                    <AppIcon name="close" :size="14" /> 驳回
                  </el-button>
                </template>
                <span v-else class="text-muted text-sm">—</span>
              </template>
            </el-table-column>
          </el-table>
          <EmptyState v-if="!loading && !items.length" :description="`暂无${tabs.find((item) => item.value === activeTab)?.label || ''}认证`" />
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="currentLabel" width="520px" destroy-on-close>
      <div v-if="current" class="cert-dialog__summary">
        <div><span>申请人</span><strong>{{ current.user_name }}（{{ current.username }}）</strong></div>
        <div><span>单位</span><strong>{{ current.unit }}</strong></div>
        <div><span>项目</span><strong>{{ current.project_title }}</strong></div>
        <div><span>申请时间</span><strong>{{ current.applied_at }}</strong></div>
      </div>
      <el-form label-position="top" class="mt-16">
        <el-form-item :label="action === 'approve' ? '审批意见（选填）' : '驳回说明（必填）'">
          <el-input v-model="comment" type="textarea" :rows="3" :placeholder="action === 'approve' ? '例如：材料完整，同意认证' : '请说明需要补充的材料'" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button :type="action === 'approve' ? 'primary' : 'danger'" :loading="submitting" @click="submitReview">
          确认{{ action === 'approve' ? '通过' : '驳回' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.cell-title {
  display: block;
  font-size: 13px;
}

.cell-sub {
  color: #909399;
  font-size: 11px;
  margin-top: 2px;
}

.cert-dialog__summary {
  display: grid;
  gap: 8px;
  padding: 14px;
  background: #f8fafc;
  border-radius: 8px;
  font-size: 13px;
}

.cert-dialog__summary div {
  display: flex;
  justify-content: space-between;
  gap: 16px;
}

.cert-dialog__summary span {
  color: #909399;
  flex-shrink: 0;
}

.cert-dialog__summary strong {
  font-weight: 500;
  text-align: right;
}
</style>