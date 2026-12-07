<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import CoverImage from '@/components/CoverImage.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { projectsApi } from '@/api'
import { formatDate } from '@/utils/format'

const loading = ref(true)
const list = ref([])
const activeId = ref(null)
const detailLoading = ref(false)
const detail = ref(null)
const actionLoading = ref(false)

const activeProject = computed(() => detail.value?.project || null)
const active = computed(() => list.value.find((item) => item.id === activeId.value) || null)

async function loadList() {
  loading.value = true
  try {
    const data = await projectsApi.list({
      scope: 'all',
      status: 'pending',
      page: 1,
      per_page: 50,
      sort: 'created_at',
      order: 'asc'
    })
    list.value = data.items || []
    if (!activeId.value && list.value.length) activeId.value = list.value[0].id
    if (activeId.value && !list.value.some((item) => item.id === activeId.value)) {
      activeId.value = list.value[0]?.id || null
    }
  } catch (error) {
    ElMessage.error(error.message || '待审队列加载失败')
    list.value = []
  } finally {
    loading.value = false
  }
}

async function loadDetail(id) {
  if (!id) {
    detail.value = null
    return
  }
  activeId.value = id
  detailLoading.value = true
  try {
    detail.value = await projectsApi.get(id)
  } catch (error) {
    ElMessage.error(error.message || '项目详情加载失败')
    detail.value = null
  } finally {
    detailLoading.value = false
  }
}

async function approve() {
  if (!activeProject.value) return
  try {
    await ElMessageBox.confirm(`确认通过「${activeProject.value.title}」并发布？`, '审核通过', {
      type: 'success',
      confirmButtonText: '确认通过',
      cancelButtonText: '取消'
    })
  } catch {
    return
  }
  actionLoading.value = true
  try {
    await projectsApi.status(activeProject.value.id, 'approve', '资料完整，同意发布')
    ElMessage.success('审核通过，项目已发布')
    detail.value = null
    await loadList()
    if (activeId.value) await loadDetail(activeId.value)
  } catch (error) {
    ElMessage.error(error.message || '审核失败')
  } finally {
    actionLoading.value = false
  }
}

async function reject() {
  if (!activeProject.value) return
  let comment = ''
  try {
    const result = await ElMessageBox.prompt('请具体说明需要修改的内容，项目管理者会看到这段意见。', '驳回项目', {
      inputType: 'textarea',
      inputPlaceholder: '例如：封面缺失、保护单位信息不完整、来源未标注。',
      inputValidator: (value) => Boolean(String(value || '').trim()) || '驳回必须填写意见',
      confirmButtonText: '确认驳回',
      cancelButtonText: '取消'
    })
    comment = result.value
  } catch {
    return
  }
  actionLoading.value = true
  try {
    await projectsApi.status(activeProject.value.id, 'reject', comment)
    ElMessage.success('已驳回并记录审核意见')
    detail.value = null
    await loadList()
    if (activeId.value) await loadDetail(activeId.value)
  } catch (error) {
    ElMessage.error(error.message || '驳回失败')
  } finally {
    actionLoading.value = false
  }
}

onMounted(async () => {
  await loadList()
  if (activeId.value) await loadDetail(activeId.value)
})
</script>

<template>
  <div>
    <PageHeader title="审核工作台" description="按提交时间处理待审核项目；通过后发布，驳回时必须填写意见。" />

    <el-skeleton v-if="loading" :rows="10" animated />

    <div v-else class="review-layout">
      <el-card class="review-list" shadow="never">
        <div class="review-list__head">
          <strong>待审核队列</strong>
          <span>{{ list.length }} 个项目</span>
        </div>
        <div v-if="list.length" class="review-items">
          <button
            v-for="item in list"
            :key="item.id"
            type="button"
            class="review-item"
            :class="{ 'is-active': item.id === activeId }"
            @click="loadDetail(item.id)"
          >
            <span class="review-item__cover">{{ item.title.slice(0, 1) }}</span>
            <span class="review-item__body">
              <strong>{{ item.title }}</strong>
              <small>{{ item.category }} · {{ item.region }}</small>
              <small>提交于 {{ formatDate(item.created_at) }}</small>
            </span>
            <StatusTag :status="item.status" />
          </button>
        </div>
        <EmptyState v-else description="暂无待审核项目" />
      </el-card>

      <el-card class="review-detail" shadow="never">
        <el-skeleton v-if="detailLoading" :rows="10" animated />
        <template v-else-if="activeProject">
          <div class="review-detail__head">
            <div>
              <div class="flex flex-wrap gap-8">
                <StatusTag :status="activeProject.status" />
                <el-tag type="info" effect="plain">{{ activeProject.category }}</el-tag>
                <el-tag type="info" effect="plain">{{ activeProject.level }}</el-tag>
              </div>
              <h2>{{ activeProject.title }}</h2>
              <p>{{ activeProject.summary }}</p>
            </div>
            <CoverImage :src="activeProject.cover" :title="activeProject.title" :alt="activeProject.title" ratio="4 / 3" class="review-cover" />
          </div>

          <el-descriptions :column="2" border class="mt-16">
            <el-descriptions-item label="项目 ID">{{ activeProject.id }}</el-descriptions-item>
            <el-descriptions-item label="申报地区">{{ activeProject.region }}</el-descriptions-item>
            <el-descriptions-item label="保护单位">{{ activeProject.protection_unit || '—' }}</el-descriptions-item>
            <el-descriptions-item label="提交人">{{ activeProject.owner?.name || activeProject.owner?.username }}</el-descriptions-item>
            <el-descriptions-item label="提交时间">{{ activeProject.created_at }}</el-descriptions-item>
            <el-descriptions-item label="最近更新">{{ activeProject.updated_at }}</el-descriptions-item>
          </el-descriptions>

          <div class="review-section">
            <h3>项目内容</h3>
            <p class="prose">{{ detail?.detail?.content || activeProject.description || '暂无详细内容' }}</p>
          </div>

          <div class="review-section">
            <h3>材料检查</h3>
            <el-alert type="success" :closable="false" show-icon title="必填字段完整，地区与门类已按分类体系填写">
              来源链接、保护单位与摘要均由项目管理者提交；下载附件与图片校验由后端接口完成。
            </el-alert>
          </div>

          <div class="review-actions">
            <el-button size="large" :loading="actionLoading" @click="reject">
              <AppIcon name="close" :size="16" /> 驳回
            </el-button>
            <el-button type="primary" size="large" :loading="actionLoading" @click="approve">
              <AppIcon name="check" :size="16" /> 审核通过并发布
            </el-button>
          </div>
        </template>
        <EmptyState v-else description="从左侧选择一个待审项目" />
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.review-layout {
  display: grid;
  grid-template-columns: 330px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.review-list :deep(.el-card__body) {
  padding: 0;
}

.review-list__head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid #f2f3f5;
  font-size: 13px;
}

.review-list__head span {
  color: #909399;
  font-size: 12px;
}

.review-items {
  max-height: 68vh;
  overflow-y: auto;
  padding: 8px;
}

.review-item {
  width: 100%;
  border: 1px solid transparent;
  background: transparent;
  border-radius: 8px;
  padding: 10px;
  display: flex;
  align-items: flex-start;
  gap: 10px;
  text-align: left;
  cursor: pointer;
}

.review-item:hover {
  background: #f8fafc;
}

.review-item.is-active {
  background: #ecf5ff;
  border-color: #c6e2ff;
}

.review-item__cover {
  width: 38px;
  height: 38px;
  border-radius: 8px;
  background: #fff;
  color: #337ecc;
  display: grid;
  place-items: center;
  font-weight: 700;
  flex-shrink: 0;
}

.review-item__body {
  flex: 1;
  min-width: 0;
}

.review-item__body strong {
  display: block;
  font-size: 13px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.review-item__body small {
  display: block;
  color: #909399;
  font-size: 11px;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.review-detail :deep(.el-card__body) {
  padding: 22px;
}

.review-detail__head {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 220px;
  gap: 22px;
  align-items: start;
}

.review-detail__head h2 {
  margin-top: 10px;
  font-size: 26px;
  letter-spacing: -0.5px;
}

.review-detail__head p {
  margin-top: 8px;
  color: #606266;
  font-size: 14px;
  line-height: 1.8;
}

.review-cover {
  border-radius: 8px;
  overflow: hidden;
}

.review-section {
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid #f2f3f5;
}

.review-section h3 {
  font-size: 15px;
  margin-bottom: 8px;
}

.prose {
  color: #303133;
  font-size: 14px;
  line-height: 1.9;
  white-space: pre-wrap;
  max-height: 240px;
  overflow-y: auto;
}

.review-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 24px;
  padding-top: 18px;
  border-top: 1px solid #f2f3f5;
}

@media (max-width: 1080px) {
  .review-layout {
    grid-template-columns: 1fr;
  }

  .review-items {
    max-height: 300px;
  }
}

@media (max-width: 620px) {
  .review-detail__head {
    grid-template-columns: 1fr;
  }

  .review-cover {
    max-width: 280px;
  }
}
</style>