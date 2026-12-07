<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { backupApi, opsApi } from '@/api'

const loading = ref(true)
const backingUp = ref(false)
const activeTab = ref('logs')
const data = ref(null)

async function load() {
  loading.value = true
  try {
    data.value = await opsApi.get(activeTab.value)
  } catch (error) {
    ElMessage.error(error.message || '运维数据加载失败')
  } finally {
    loading.value = false
  }
}

async function backup() {
  backingUp.value = true
  try {
    await backupApi.download()
    ElMessage.success('备份文件已开始下载')
  } catch (error) {
    ElMessage.error(error.message || '备份下载失败')
  } finally {
    backingUp.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="系统运维" description="查看服务状态、系统信息、备份与操作日志；仅系统管理员可访问。">
      <template #actions>
        <el-button type="primary" :loading="backingUp" @click="backup">
          <AppIcon name="download" :size="16" /> 下载数据备份
        </el-button>
      </template>
    </PageHeader>

    <el-skeleton v-if="loading && !data" :rows="8" animated />

    <template v-else-if="data">
      <div class="stat-grid">
        <StatCard label="运行时长" :value="data.stats?.uptime || '—'" icon="timer" tone="primary" />
        <StatCard label="数据库大小" :value="data.stats?.db_size || '—'" icon="coin" tone="success" />
        <StatCard label="今日请求" :value="data.stats?.requests_today || 0" suffix="次" icon="chart" tone="warning" />
        <StatCard label="错误率" :value="data.stats?.error_rate || '—'" icon="warning" tone="danger" />
      </div>

      <div class="ops-grid mt-16">
        <el-card shadow="never">
          <div class="card-head">
            <strong>服务状态</strong>
            <el-tag type="success" effect="light">运行正常</el-tag>
          </div>
          <div class="service-list">
            <div class="service-item">
              <span class="service-dot"></span>
              <div><strong>Web 服务</strong><small>Waitress · 127.0.0.1:8000</small></div>
              <el-tag type="success" size="small">正常</el-tag>
            </div>
            <div class="service-item">
              <span class="service-dot"></span>
              <div><strong>SQLite</strong><small>WAL 模式 · 每日 03:00 备份</small></div>
              <el-tag type="success" size="small">正常</el-tag>
            </div>
            <div class="service-item">
              <span class="service-dot"></span>
              <div><strong>AI 索引</strong><small>bge-m3 · qwen-turbo</small></div>
              <el-tag type="success" size="small">正常</el-tag>
            </div>
          </div>
        </el-card>

        <el-card shadow="never">
          <div class="card-head"><strong>系统信息</strong></div>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="框架">{{ data.info?.framework }}</el-descriptions-item>
            <el-descriptions-item label="Python">{{ data.info?.python }}</el-descriptions-item>
            <el-descriptions-item label="数据库">{{ data.info?.database }}</el-descriptions-item>
            <el-descriptions-item label="部署">{{ data.info?.deploy }}</el-descriptions-item>
            <el-descriptions-item label="嵌入模型">{{ data.info?.embedding }}</el-descriptions-item>
            <el-descriptions-item label="生成模型">{{ data.info?.model }}</el-descriptions-item>
            <el-descriptions-item label="数据表">{{ data.info?.tables }} 张</el-descriptions-item>
            <el-descriptions-item label="备份策略">{{ data.info?.backup }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </div>

      <el-card class="mt-16" shadow="never">
        <el-tabs v-model="activeTab" @tab-change="load">
          <el-tab-pane label="操作日志" name="logs">
            <el-table :data="data.logs || []">
              <el-table-column prop="created_at" label="时间" width="170" />
              <el-table-column prop="username" label="操作人" width="110" />
              <el-table-column prop="action" label="操作" width="150" />
              <el-table-column prop="target" label="对象" min-width="200" />
              <el-table-column prop="ip" label="IP" width="130" />
            </el-table>
            <EmptyState v-if="!data.logs?.length" description="暂无操作日志" />
          </el-tab-pane>
          <el-tab-pane label="系统信息" name="info">
            <p class="muted-note">系统信息见上方卡片。生产环境将接入真实监控指标、备份记录与告警。</p>
          </el-tab-pane>
        </el-tabs>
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

.ops-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.card-head strong {
  font-size: 14px;
}

.service-list {
  display: grid;
  gap: 10px;
}

.service-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px dashed #f2f3f5;
}

.service-item:last-child {
  border-bottom: 0;
}

.service-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #67c23a;
  flex-shrink: 0;
}

.service-item div {
  flex: 1;
}

.service-item strong {
  display: block;
  font-size: 13px;
}

.service-item small {
  display: block;
  color: #909399;
  font-size: 11px;
}

@media (max-width: 900px) {
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .ops-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 520px) {
  .stat-grid {
    grid-template-columns: 1fr;
  }
}
</style>