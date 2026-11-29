<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import AppIcon from '@/components/AppIcon.vue'
import { meApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { ROLE_LABELS } from '@/utils/constants'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(true)
const savingProfile = ref(false)
const savingPassword = ref(false)
const profileRef = ref()
const passwordRef = ref()

const profile = reactive({
  real_name: '',
  email: '',
  phone: '',
  organization: ''
})

const password = reactive({
  old_password: '',
  new_password: '',
  confirm: ''
})

const profileRules = {
  real_name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  email: [{ type: 'email', message: '请输入有效邮箱', trigger: 'blur' }]
}

function validateConfirm(rule, value, callback) {
  if (!value) callback(new Error('请再次输入新密码'))
  else if (value !== password.new_password) callback(new Error('两次输入的新密码不一致'))
  else callback()
}

const passwordRules = {
  old_password: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 8, message: '新密码至少 8 位', trigger: 'blur' }
  ],
  confirm: [{ required: true, validator: validateConfirm, trigger: 'blur' }]
}

async function load() {
  loading.value = true
  try {
    const data = await meApi.get()
    const user = data.user || data
    Object.assign(profile, {
      real_name: user.real_name || '',
      email: user.email || '',
      phone: user.phone || '',
      organization: user.organization || ''
    })
  } catch (error) {
    ElMessage.error(error.message || '个人资料加载失败')
  } finally {
    loading.value = false
  }
}

async function saveProfile() {
  const valid = await profileRef.value?.validate().catch(() => false)
  if (!valid) return
  savingProfile.value = true
  try {
    const data = await meApi.updateProfile({ ...profile })
    if (data.user) auth.user = data.user
    ElMessage.success('个人资料已保存')
  } catch (error) {
    ElMessage.error(error.message || '保存失败')
  } finally {
    savingProfile.value = false
  }
}

async function savePassword() {
  const valid = await passwordRef.value?.validate().catch(() => false)
  if (!valid) return
  savingPassword.value = true
  try {
    await meApi.updatePassword({
      old_password: password.old_password,
      new_password: password.new_password
    })
    ElMessage.success('密码已更新，请重新登录')
    password.old_password = ''
    password.new_password = ''
    password.confirm = ''
    window.setTimeout(async () => {
      await auth.logout()
      router.replace({ name: 'login' })
    }, 900)
  } catch (error) {
    ElMessage.error(error.message || '密码更新失败')
  } finally {
    savingPassword.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <PageHeader title="个人中心" description="维护基本资料与登录密码；系统管理员账号只由命令行维护。" />

    <el-skeleton v-if="loading" :rows="8" animated />

    <div v-else class="profile-layout">
      <el-card shadow="never" class="profile-card">
        <div class="profile-head">
          <el-avatar :size="58" class="profile-avatar">{{ auth.displayName.slice(0, 1) }}</el-avatar>
          <div>
            <h2>{{ auth.displayName }}</h2>
            <p>{{ auth.user?.username }} · {{ ROLE_LABELS[auth.role] }}</p>
          </div>
        </div>
        <el-descriptions :column="1" border size="small" class="mt-16">
          <el-descriptions-item label="用户名">{{ auth.user?.username }}</el-descriptions-item>
          <el-descriptions-item label="角色">{{ ROLE_LABELS[auth.role] }}</el-descriptions-item>
          <el-descriptions-item label="账号状态">{{ auth.user?.status === 'active' ? '启用' : auth.user?.status }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ auth.user?.created_at || '—' }}</el-descriptions-item>
        </el-descriptions>
        <p class="muted-note mt-16">
          账号注销采用软删除并匿名化处理；项目管理者注销前需先撤销项目认证。
        </p>
      </el-card>

      <div class="profile-main">
        <el-card shadow="never">
          <div class="card-head"><strong><AppIcon name="user" :size="16" /> 基本资料</strong></div>
          <el-form ref="profileRef" :model="profile" :rules="profileRules" label-position="top">
            <div class="form-grid">
              <el-form-item label="姓名 / 显示名" prop="real_name">
                <el-input v-model="profile.real_name" />
              </el-form-item>
              <el-form-item label="邮箱" prop="email">
                <el-input v-model="profile.email" />
              </el-form-item>
              <el-form-item label="手机号">
                <el-input v-model="profile.phone" />
              </el-form-item>
              <el-form-item label="所属单位">
                <el-input v-model="profile.organization" />
              </el-form-item>
            </div>
            <el-button type="primary" :loading="savingProfile" @click="saveProfile">保存资料</el-button>
          </el-form>
        </el-card>

        <el-card shadow="never" class="mt-16">
          <div class="card-head"><strong><AppIcon name="lock" :size="16" /> 修改密码</strong></div>
          <el-form ref="passwordRef" :model="password" :rules="passwordRules" label-position="top">
            <el-form-item label="当前密码" prop="old_password">
              <el-input v-model="password.old_password" type="password" show-password />
            </el-form-item>
            <div class="form-grid">
              <el-form-item label="新密码" prop="new_password">
                <el-input v-model="password.new_password" type="password" show-password placeholder="至少 8 位" />
              </el-form-item>
              <el-form-item label="确认新密码" prop="confirm">
                <el-input v-model="password.confirm" type="password" show-password />
              </el-form-item>
            </div>
            <el-button type="primary" :loading="savingPassword" @click="savePassword">更新密码</el-button>
          </el-form>
        </el-card>
      </div>
    </div>
  </div>
</template>

<style scoped>
.profile-layout {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.profile-head {
  display: flex;
  align-items: center;
  gap: 14px;
}

.profile-avatar {
  background: #409eff;
  font-size: 22px;
  flex-shrink: 0;
}

.profile-head h2 {
  font-size: 20px;
}

.profile-head p {
  color: #909399;
  font-size: 12px;
  margin-top: 2px;
}

.profile-main {
  min-width: 0;
}

.card-head {
  margin-bottom: 14px;
  font-size: 14px;
}

.card-head strong {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 16px;
}

@media (max-width: 900px) {
  .profile-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 620px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>