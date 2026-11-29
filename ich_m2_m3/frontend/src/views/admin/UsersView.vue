<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import PaginationBar from '@/components/PaginationBar.vue'
import EmptyState from '@/components/EmptyState.vue'
import AppIcon from '@/components/AppIcon.vue'
import { usersApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { PAGE_SIZE, ROLE_LABELS, USER_STATUS_LABELS, USER_STATUS_TYPES } from '@/utils/constants'

const auth = useAuthStore()
const loading = ref(true)
const items = ref([])
const total = ref(0)
const page = ref(1)
const filters = reactive({ q: '', role: '', status: '' })
const dialogVisible = ref(false)
const editing = ref(null)
const formRef = ref()
const saving = ref(false)

const form = reactive({
  username: '',
  real_name: '',
  role: 'user',
  email: '',
  phone: '',
  password: '',
  status: 'active'
})

const roleOptions = computed(() => {
  const rows = [
    { value: 'user', label: '普通用户' },
    { value: 'manager', label: '项目管理者' }
  ]
  if (auth.role === 'sysadmin') rows.push({ value: 'admin', label: '管理员' })
  return rows
})

const isEdit = computed(() => Boolean(editing.value))
const dialogTitle = computed(() => (isEdit.value ? '编辑用户' : '新建用户'))

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9_]{4,20}$/, message: '4–20 位字母、数字或下划线', trigger: 'blur' }
  ],
  real_name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
  email: [{ type: 'email', message: '请输入有效邮箱', trigger: 'blur' }],
  password: [
    {
      validator: (rule, value, callback) => {
        if (!isEdit.value && !value) callback(new Error('请设置初始密码'))
        else if (value && value.length < 8) callback(new Error('密码至少 8 位'))
        else callback()
      },
      trigger: 'blur'
    }
  ]
}

async function load() {
  loading.value = true
  try {
    const data = await usersApi.list({
      q: filters.q || undefined,
      role: filters.role || undefined,
      status: filters.status || undefined,
      page: page.value,
      per_page: PAGE_SIZE
    })
    items.value = data.items || []
    total.value = data.total || 0
  } catch (error) {
    ElMessage.error(error.message || '用户列表加载失败')
    items.value = []
  } finally {
    loading.value = false
  }
}

function resetForm() {
  Object.assign(form, {
    username: '',
    real_name: '',
    role: 'user',
    email: '',
    phone: '',
    password: '',
    status: 'active'
  })
  formRef.value?.clearValidate?.()
}

function openCreate() {
  editing.value = null
  resetForm()
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    username: row.username,
    real_name: row.real_name || '',
    role: row.role,
    email: row.email || '',
    phone: row.phone || '',
    password: '',
    status: row.status || 'active'
  })
  dialogVisible.value = true
}

async function save() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    if (isEdit.value) {
      await usersApi.update(editing.value.id, {
        real_name: form.real_name,
        role: form.role,
        email: form.email,
        phone: form.phone,
        status: form.status
      })
      ElMessage.success('用户资料已更新')
    } else {
      await usersApi.create({
        username: form.username,
        real_name: form.real_name,
        role: form.role,
        email: form.email,
        phone: form.phone,
        password: form.password
      })
      ElMessage.success('用户已创建')
    }
    dialogVisible.value = false
    await load()
  } catch (error) {
    ElMessage.error(error.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row, value) {
  if (row.username === auth.user?.username) {
    ElMessage.warning('不能禁用当前登录账号')
    return
  }
  if (!value) {
    try {
      await ElMessageBox.confirm(`确认禁用「${row.real_name || row.username}」的账号？`, '禁用账号', {
        type: 'warning',
        confirmButtonText: '确认禁用',
        cancelButtonText: '取消'
      })
    } catch {
      return
    }
  }
  try {
    await usersApi.update(row.id, { status: value ? 'active' : 'disabled' })
    ElMessage.success(value ? '账号已启用' : '账号已禁用')
    await load()
  } catch (error) {
    ElMessage.error(error.message || '状态更新失败')
  }
}

function changePage(value) {
  page.value = value
  load()
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="用户管理" description="维护四类角色、账号状态与联系方式；管理员权限仅系统管理员可授权。">
      <template #actions>
        <el-button type="primary" @click="openCreate">
          <AppIcon name="plus" :size="16" /> 新建用户
        </el-button>
      </template>
    </PageHeader>

    <el-card shadow="never">
      <div class="filter-grid">
        <el-input v-model="filters.q" placeholder="用户名、姓名、手机号" clearable @keyup.enter="page = 1; load()">
          <template #prefix><AppIcon name="search" :size="16" /></template>
        </el-input>
        <el-select v-model="filters.role" placeholder="全部角色" clearable>
          <el-option v-for="item in Object.entries(ROLE_LABELS)" :key="item[0]" :label="item[1]" :value="item[0]" />
        </el-select>
        <el-select v-model="filters.status" placeholder="全部状态" clearable>
          <el-option v-for="item in Object.entries(USER_STATUS_LABELS)" :key="item[0]" :label="item[1]" :value="item[0]" />
        </el-select>
        <el-button type="primary" @click="page = 1; load()">查询</el-button>
        <el-button @click="filters.q = ''; filters.role = ''; filters.status = ''; page = 1; load()">重置</el-button>
      </div>

      <el-table v-loading="loading" :data="items" class="mt-16">
        <el-table-column label="用户" min-width="180">
          <template #default="{ row }">
            <div class="user-cell">
              <el-avatar :size="32" class="user-cell__avatar">{{ (row.real_name || row.username).slice(0, 1) }}</el-avatar>
              <div>
                <strong>{{ row.real_name || row.username }}</strong>
                <small>{{ row.username }}</small>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="角色" width="120">
          <template #default="{ row }">{{ ROLE_LABELS[row.role] || row.role }}</template>
        </el-table-column>
        <el-table-column prop="phone" label="手机号" width="130">
          <template #default="{ row }">{{ row.phone || '—' }}</template>
        </el-table-column>
        <el-table-column prop="email" label="邮箱" min-width="180" show-overflow-tooltip />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="USER_STATUS_TYPES[row.status]">{{ USER_STATUS_LABELS[row.status] || row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="启用" width="90">
          <template #default="{ row }">
            <el-switch
              :model-value="row.status === 'active'"
              :disabled="row.username === auth.user?.username"
              @change="(value) => toggleStatus(row, value)"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          </template>
        </el-table-column>
      </el-table>

      <EmptyState v-if="!loading && !items.length" description="暂无用户" />
      <PaginationBar :total="total" :page="page" :per-page="PAGE_SIZE" @update:page="changePage" />
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="560px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-grid">
          <el-form-item label="用户名" prop="username">
            <el-input v-model="form.username" :disabled="isEdit" placeholder="4–20 位字母、数字或下划线" />
          </el-form-item>
          <el-form-item label="姓名" prop="real_name">
            <el-input v-model="form.real_name" placeholder="真实姓名或显示名" />
          </el-form-item>
          <el-form-item label="角色" prop="role">
            <el-select v-model="form.role" :disabled="isEdit">
              <el-option v-for="item in roleOptions" :key="item.value" :label="item.label" :value="item.value" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="isEdit" label="状态">
            <el-select v-model="form.status">
              <el-option label="启用" value="active" />
              <el-option label="已禁用" value="disabled" />
            </el-select>
          </el-form-item>
          <el-form-item label="邮箱" prop="email">
            <el-input v-model="form.email" placeholder="name@example.org" />
          </el-form-item>
          <el-form-item label="手机号">
            <el-input v-model="form.phone" placeholder="选填" />
          </el-form-item>
          <el-form-item v-if="!isEdit" label="初始密码" prop="password" class="span-2">
            <el-input v-model="form.password" type="password" show-password placeholder="至少 8 位，包含字母与数字" />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.filter-grid {
  display: grid;
  grid-template-columns: minmax(220px, 1fr) 150px 150px auto auto;
  gap: 10px;
  align-items: center;
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 9px;
}

.user-cell__avatar {
  background: #ecf5ff;
  color: #337ecc;
  font-size: 13px;
  flex-shrink: 0;
}

.user-cell strong {
  display: block;
  font-size: 13px;
}

.user-cell small {
  display: block;
  color: #909399;
  font-size: 11px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 16px;
}

.span-2 {
  grid-column: 1 / -1;
}

@media (max-width: 900px) {
  .filter-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 620px) {
  .filter-grid,
  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>