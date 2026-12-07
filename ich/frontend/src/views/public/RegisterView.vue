<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from '@/components/AppIcon.vue'
import { authApi } from '@/api'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const showPassword = ref(false)

const form = reactive({
  username: '',
  real_name: '',
  email: '',
  password: '',
  password2: '',
  role: 'user',
  agree: false
})

function validateConfirm(rule, value, callback) {
  if (!value) callback(new Error('请再次输入密码'))
  else if (value !== form.password) callback(new Error('两次输入的密码不一致'))
  else callback()
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    {
      pattern: /^[a-zA-Z0-9_]{4,20}$/,
      message: '用户名为 4–20 位字母、数字或下划线',
      trigger: 'blur'
    }
  ],
  real_name: [{ required: true, message: '请输入姓名或显示名', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入有效的邮箱地址', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    {
      pattern: /^(?=.*[A-Za-z])(?=.*\d).{8,}$/,
      message: '密码至少 8 位，且包含字母与数字',
      trigger: 'blur'
    }
  ],
  password2: [{ required: true, validator: validateConfirm, trigger: 'blur' }],
  agree: [
    {
      validator: (rule, value, callback) =>
        value ? callback() : callback(new Error('请先阅读并同意用户协议与隐私说明')),
      trigger: 'change'
    }
  ]
}

async function submit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    await authApi.register({
      username: form.username.trim(),
      real_name: form.real_name.trim(),
      email: form.email.trim(),
      password: form.password,
      role: form.role
    })
    ElMessage.success('注册成功，请登录')
    router.push({ name: 'login', query: { username: form.username.trim() } })
  } catch (error) {
    ElMessage.error(error.message || '注册失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-box auth-box--register">
    <div class="auth-box__head">
      <h2>创建账号</h2>
      <p>公开注册只开放普通用户与项目管理者；管理员权限由系统管理员在用户管理中授权，不通过注册产生。</p>
    </div>

    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large" @submit.prevent="submit">
      <el-form-item label="用户名" prop="username">
        <el-input v-model="form.username" placeholder="4–20 位字母、数字或下划线" autocomplete="username">
          <template #prefix><AppIcon name="user" :size="16" /></template>
        </el-input>
      </el-form-item>

      <el-form-item label="姓名 / 显示名" prop="real_name">
        <el-input v-model="form.real_name" placeholder="用于后台与审核记录展示" autocomplete="name">
          <template #prefix><AppIcon name="user" :size="16" /></template>
        </el-input>
      </el-form-item>

      <el-form-item label="邮箱" prop="email">
        <el-input v-model="form.email" placeholder="用于账号找回与审核反馈" autocomplete="email">
          <template #prefix><AppIcon name="message" :size="16" /></template>
        </el-input>
      </el-form-item>

      <el-form-item label="密码" prop="password">
        <el-input
          v-model="form.password"
          :type="showPassword ? 'text' : 'password'"
          placeholder="至少 8 位，包含字母与数字"
          autocomplete="new-password"
        >
          <template #prefix><AppIcon name="lock" :size="16" /></template>
          <template #suffix>
            <button class="password-toggle" type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword">
              <AppIcon name="eye" :size="16" />
            </button>
          </template>
        </el-input>
      </el-form-item>

      <el-form-item label="确认密码" prop="password2">
        <el-input v-model="form.password2" type="password" placeholder="再次输入密码" autocomplete="new-password">
          <template #prefix><AppIcon name="lock" :size="16" /></template>
        </el-input>
      </el-form-item>

      <el-form-item label="注册身份" prop="role">
        <el-radio-group v-model="form.role">
          <el-radio-button value="user">普通用户</el-radio-button>
          <el-radio-button value="manager">项目管理者</el-radio-button>
        </el-radio-group>
        <div class="field-help">项目管理者需后续申请项目认证，审批通过后才能编辑对应项目。</div>
      </el-form-item>

      <el-form-item prop="agree">
        <el-checkbox v-model="form.agree">
          我已阅读并同意
          <router-link to="/terms" target="_blank">用户协议</router-link>
          与
          <router-link to="/privacy" target="_blank">隐私说明</router-link>
        </el-checkbox>
      </el-form-item>

      <el-button class="auth-submit" type="primary" native-type="submit" :loading="loading">注册账号</el-button>
    </el-form>

    <p class="auth-switch">已有账号？<router-link to="/login">直接登录</router-link></p>
    <p class="auth-note">
      密码由服务端使用 Werkzeug 哈希保存，注册与登录请求启用 CSRF；联系方式按最小必要原则收集。
    </p>
  </div>
</template>

<style scoped>
.auth-box {
  width: min(440px, 100%);
}

.auth-box__head {
  margin-bottom: 22px;
}

.auth-box__head h2 {
  font-size: 24px;
  font-weight: 600;
  line-height: 1.35;
}

.auth-box__head p {
  margin-top: 8px;
  color: #909399;
  font-size: 13px;
}

.password-toggle {
  border: 0;
  background: transparent;
  color: #909399;
  display: grid;
  place-items: center;
  cursor: pointer;
  padding: 0;
}

.field-help {
  margin-top: 4px;
  color: #a8abb2;
  font-size: 11px;
  line-height: 1.6;
}

.auth-submit {
  width: 100%;
}

.auth-switch {
  margin-top: 20px;
  text-align: center;
  color: #909399;
  font-size: 13px;
}

.auth-note {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px dashed #ebeef5;
  color: #a8abb2;
  font-size: 11px;
  line-height: 1.8;
}
</style>