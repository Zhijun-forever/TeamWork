<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { taxonomyApi } from '@/api'

const loading = ref(true)
const activeTab = ref('region')
const data = ref({ regions: [], categories: [], tags: [] })
const dialogVisible = ref(false)
const editing = ref(null)
const saving = ref(false)
const formRef = ref()

const form = reactive({
  name: '',
  code: '',
  parent_id: null,
  level: 'province',
  sort_order: 0,
  description: ''
})

const tabs = [
  { value: 'region', label: '地区' },
  { value: 'category', label: '门类' },
  { value: 'tag', label: '标签' }
]

const typeLabel = computed(() => tabs.find((item) => item.value === activeTab.value)?.label || '分类')
const parentOptions = computed(() => data.value.regions.filter((item) => item.level === 'province'))

const rows = computed(() => {
  if (activeTab.value === 'region') return data.value.regions
  if (activeTab.value === 'category') return data.value.categories
  return data.value.tags
})

async function load() {
  loading.value = true
  try {
    data.value = await taxonomyApi.get()
  } catch (error) {
    ElMessage.error(error.message || '分类数据加载失败')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = null
  Object.assign(form, {
    name: '',
    code: '',
    parent_id: null,
    level: activeTab.value === 'region' ? 'province' : '',
    sort_order: 0,
    description: ''
  })
  formRef.value?.clearValidate?.()
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    name: row.name || '',
    code: row.code || '',
    parent_id: row.parent_id || null,
    level: row.level || (activeTab.value === 'region' ? 'province' : ''),
    sort_order: row.sort_order || 0,
    description: row.description || ''
  })
  dialogVisible.value = true
}

async function save() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    await taxonomyApi.save({
      type: activeTab.value,
      action: editing.value ? 'update' : 'create',
      id: editing.value?.id,
      name: form.name.trim(),
      code: form.code.trim(),
      parent_id: form.parent_id,
      level: form.level,
      sort_order: Number(form.sort_order) || 0,
      description: form.description.trim()
    })
    ElMessage.success(editing.value ? '分类已更新' : '分类已创建')
    dialogVisible.value = false
    await load()
  } catch (error) {
    ElMessage.error(error.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确认删除「${row.name}」？被项目引用的分类不能删除。`, '删除分类', {
      type: 'warning',
      confirmButtonText: '确认删除',
      cancelButtonText: '取消'
    })
  } catch {
    return
  }
  try {
    await taxonomyApi.save({ type: activeTab.value, action: 'delete', id: row.id })
    ElMessage.success('分类已删除')
    await load()
  } catch (error) {
    ElMessage.error(error.message || '删除失败')
  }
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="分类体系" description="维护地区、门类与标签字典；被项目引用的分类禁止删除。">
      <template #actions>
        <el-button type="primary" @click="openCreate">
          <AppIcon name="plus" :size="16" /> 新建{{ typeLabel }}
        </el-button>
      </template>
    </PageHeader>

    <el-card shadow="never">
      <el-tabs v-model="activeTab">
        <el-tab-pane v-for="tab in tabs" :key="tab.value" :label="tab.label" :name="tab.value">
          <el-table v-loading="loading" :data="rows">
            <el-table-column prop="name" :label="`${typeLabel}名称`" min-width="180">
              <template #default="{ row }">
                <strong class="cell-title">{{ row.name }}</strong>
                <div v-if="row.description" class="cell-sub">{{ row.description }}</div>
              </template>
            </el-table-column>
            <el-table-column v-if="activeTab === 'category'" prop="code" label="编码" width="110" />
            <el-table-column v-if="activeTab === 'region'" label="层级" width="110">
              <template #default="{ row }">{{ row.level === 'province' ? '省级' : row.level === 'city' ? '市级' : '县级' }}</template>
            </el-table-column>
            <el-table-column v-if="activeTab === 'region'" label="上级" width="140">
              <template #default="{ row }">
                {{ data.regions.find((item) => item.id === row.parent_id)?.name || '—' }}
              </template>
            </el-table-column>
            <el-table-column v-if="activeTab !== 'tag'" label="项目数" width="100" align="right">
              <template #default="{ row }">{{ row.project_count || 0 }}</template>
            </el-table-column>
            <el-table-column prop="sort_order" label="排序" width="90" align="right" />
            <el-table-column label="操作" width="130" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
                <el-button link type="danger" @click="remove(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <EmptyState v-if="!loading && !rows.length" :description="`暂无${typeLabel}`" />
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="`${editing ? '编辑' : '新建'}${typeLabel}`" width="520px" destroy-on-close>
      <el-form ref="formRef" :model="form" label-position="top">
        <el-form-item label="名称" prop="name" :rules="[{ required: true, message: '请输入名称', trigger: 'blur' }]">
          <el-input v-model="form.name" placeholder="例如：黔东南州 / 传统美术 / 手工技艺" />
        </el-form-item>
        <div v-if="activeTab === 'category'" class="form-grid">
          <el-form-item label="编码">
            <el-input v-model="form.code" placeholder="例如：C08" />
          </el-form-item>
          <el-form-item label="排序">
            <el-input-number v-model="form.sort_order" :min="0" />
          </el-form-item>
        </div>
        <div v-if="activeTab === 'region'" class="form-grid">
          <el-form-item label="层级">
            <el-select v-model="form.level">
              <el-option label="省级" value="province" />
              <el-option label="市级" value="city" />
              <el-option label="县级" value="county" />
            </el-select>
          </el-form-item>
          <el-form-item label="上级地区">
            <el-select v-model="form.parent_id" placeholder="省级可留空" clearable filterable>
              <el-option v-for="item in parentOptions" :key="item.id" :label="item.name" :value="item.id" />
            </el-select>
          </el-form-item>
        </div>
        <el-form-item v-if="activeTab !== 'tag'" label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="选填，用于管理员备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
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

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 16px;
}

@media (max-width: 520px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>