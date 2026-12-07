<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from '@/components/AppIcon.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const formRef = ref()
const loading = ref(false)
const showPassword = ref(false)
const form = reactive({
  username: '',
  password: '',
  remember: true
})

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' }
  ]
}

function safeRedirect() {
  const redirect = String(route.query.redirect || '')
  if (redirect.startsWith('/') && !redirect.startsWith('//')) return redirect
  return auth.homePath
}

async function submit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    await auth.login({
      username: form.username.trim(),
      password: form.password,
      remember: form.remember
    })
    ElMessage.success('登录成功')
    router.replace(safeRedirect())
  } catch (error) {
    ElMessage.error(error.message || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-box">
    <div class="auth-box__head">
      <h2>欢迎回来</h2>
      <p>登录后可管理项目、查看审核状态，并使用 AI 知识问答。</p>
    </div>

    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large" @submit.prevent="submit">
      <el-form-item label="账号" prop="username">
        <el-input v-model="form.username" placeholder="用户名 / 邮箱" autocomplete="username">
          <template #prefix><AppIcon name="user" :size="16" /></template>
        </el-input>
      </el-form-item>

      <el-form-item label="密码" prop="password">
        <el-input
          v-model="form.password"
          :type="showPassword ? 'text' : 'password'"
          placeholder="请输入密码"
          autocomplete="current-password"
          @keyup.enter="submit"
        >
          <template #prefix><AppIcon name="lock" :size="16" /></template>
          <template #suffix>
            <button class="password-toggle" type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword">
              <AppIcon name="eye" :size="16" />
            </button>
          </template>
        </el-input>
      </el-form-item>

      <div class="auth-row">
        <el-checkbox v-model="form.remember">记住我</el-checkbox>
        <a href="#" @click.prevent="ElMessage.info('请联系系统管理员重置密码，或使用绑定邮箱找回。')">忘记密码？</a>
      </div>

      <el-button class="auth-submit" type="primary" native-type="submit" :loading="loading">登录</el-button>
    </el-form>

    <p class="auth-switch">还没有账号？<router-link to="/register">注册新账号</router-link></p>
    <p class="auth-note">
      正式环境使用 Flask-Login 会话 Cookie、Werkzeug 密码哈希、CSRF 与服务端逐路由鉴权。
      开发环境测试账号见 README，不会出现在生产构建中。
    </p>
  </div>
</template>

<style scoped>
.auth-box {
  width: min(380px, 100%);
}

.auth-box__head {
  margin-bottom: 26px;
}

.auth-box__head h2 {
  font-size: 24px;
  font-weight: 600;
  line-height: 1.35;
}

.auth-box__head p {
  margin-top: 7px;
  color: #909399;
  font-size: 13px;
}

.auth-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 4px 0 20px;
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

.auth-submit {
  width: 100%;
}

.auth-switch {
  margin-top: 22px;
  text-align: center;
  color: #909399;
  font-size: 13px;
}

.auth-note {
  margin-top: 22px;
  padding-top: 14px;
  border-top: 1px dashed #ebeef5;
  color: #a8abb2;
  font-size: 11px;
  line-height: 1.8;
}
</style>