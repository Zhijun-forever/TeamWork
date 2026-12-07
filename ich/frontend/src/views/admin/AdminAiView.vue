<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { aiApi, statsApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { AI_MODE_LABELS } from '@/utils/constants'

const auth = useAuthStore()
const loading = ref(true)
const rebuilding = ref(false)
const logs = ref([])
const total = ref(0)
const stats = ref(null)

async function load() {
  loading.value = true
  try {
    const [logData, statData] = await Promise.all([
      aiApi.logs({ page: 1, per_page: 20 }),
      statsApi.get()
    ])
    logs.value = logData.items || []
    total.value = logData.total || 0
    stats.value = statData
  } catch (error) {
    ElMessage.error(error.message || 'AI 知识库数据加载失败')
  } finally {
    loading.value = false
  }
}

async function rebuild() {
  if (auth.role !== 'sysadmin') {
    ElMessage.warning('只有系统管理员可以重建 AI 索引')
    return
  }
  try {
    await ElMessageBox.confirm('重建索引会重新切分已发布公开项目并生成向量，确认继续？', '重建 AI 知识库', {
      type: 'warning',
      confirmButtonText: '开始重建',
      cancelButtonText: '取消'
    })
  } catch {
    return
  }
  rebuilding.value = true
  try {
    const data = await aiApi.rebuild()
    ElMessage.success(`索引重建完成：${data.projects} 个项目、${data.chunks} 个知识块`)
    await load()
  } catch (error) {
    ElMessage.error(error.message || '索引重建失败')
  } finally {
    rebuilding.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="AI 知识库" description="管理公开项目语料的索引与问答日志；索引仅包含已发布且公开的项目。">
      <template #actions>
        <el-button type="primary" :loading="rebuilding" @click="rebuild">
          <AppIcon name="refresh" :size="16" /> 重建索引
        </el-button>
      </template>
    </PageHeader>

    <div class="stat-grid">
      <StatCard label="项目总数" :value="stats?.projects || 0" suffix="个" icon="folder" tone="primary" />
      <StatCard label="知识块（估算）" :value="stats?.projects ? Math.round(stats.projects * 0.8) : 0" suffix="块" icon="collection" tone="success" />
      <StatCard label="今日问答" :value="logs.length" suffix="次" icon="chat" tone="warning" />
      <StatCard label="索引状态" value="正常" icon="check" tone="success" />
    </div>

    <el-alert type="info" :closable="false" show-icon class="mt-16" title="索引范围">
      仅索引 status=published 且 visibility=public 的项目；审核意见、用户信息、草稿与未公开项目不会进入 AI 语料。
    </el-alert>

    <el-card class="mt-16" shadow="never">
      <div class="card-head">
        <div>
          <strong>问答日志</strong>
          <span>最近 {{ total }} 条提问记录</span>
        </div>
      </div>
      <el-table v-loading="loading" :data="logs">
        <el-table-column type="index" label="#" width="50" />
        <el-table-column prop="user" label="用户" width="110" />
        <el-table-column prop="question" label="问题" min-width="260" show-overflow-tooltip />
        <el-table-column label="模式" width="120">
          <template #default="{ row }">
            <el-tag size="small" type="info" effect="plain">{{ AI_MODE_LABELS[row.mode] || row.mode }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="remaining" label="剩余额度" width="100" align="right" />
        <el-table-column prop="created_at" label="时间" width="170" />
      </el-table>
      <EmptyState v-if="!loading && !logs.length" description="暂无问答日志" />
    </el-card>
  </div>
</template>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.card-head strong {
  font-size: 14px;
}

.card-head span {
  color: #909399;
  font-size: 12px;
}

@media (max-width: 900px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 520px) {
  .stat-grid {
    grid-template-columns: 1fr;
  }
}
</style>