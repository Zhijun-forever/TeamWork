<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from './AppIcon.vue'
import { useAuthStore } from '@/stores/auth'
import { ROLE_LABELS } from '@/utils/constants'

defineProps({
  title: { type: String, default: '' }
})

const emit = defineEmits(['toggle-aside'])
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const keyword = ref('')
const env = window.FEIYI_ENV || {}

const crumb = computed(() => route.meta?.title || '工作台')

function search() {
  const q = keyword.value.trim()
  router.push({ path: '/admin/projects', query: q ? { q } : {} })
}

async function handleCommand(command) {
  if (command === 'logout') {
    await auth.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
    return
  }
  if (command) router.push(command)
}
</script>

<template>
  <header class="admin-topbar">
    <div class="admin-topbar__left">
      <button class="topbar-icon-btn" type="button" aria-label="展开或收起侧栏" @click="emit('toggle-aside')">
        <AppIcon name="menu" :size="20" />
      </button>
      <el-breadcrumb separator="/">
        <el-breadcrumb-item :to="{ path: '/admin/dashboard' }">后台</el-breadcrumb-item>
        <el-breadcrumb-item>{{ crumb }}</el-breadcrumb-item>
      </el-breadcrumb>
    </div>

    <div class="admin-topbar__right">
      <form class="topbar-search" role="search" @submit.prevent="search">
        <el-input v-model="keyword" placeholder="搜索项目、用户、知识块" clearable>
          <template #prefix><AppIcon name="search" :size="15" /></template>
        </el-input>
      </form>
      <a class="topbar-icon-btn" href="/help" target="_blank" rel="noopener" aria-label="帮助中心">
        <AppIcon name="help" :size="19" />
      </a>
      <span class="topbar-divider"></span>

      <el-dropdown trigger="click" @command="handleCommand">
        <button class="topbar-user" type="button">
          <el-avatar :size="32" class="topbar-user__avatar">
            {{ auth.displayName.slice(0, 1) }}
          </el-avatar>
          <span class="topbar-user__text">
            <strong>{{ auth.displayName }}</strong>
            <small>{{ ROLE_LABELS[auth.role] }}</small>
          </span>
          <AppIcon name="chevronDown" :size="14" />
        </button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item disabled>
              {{ env.dev ? '开发环境' : '生产环境' }} · {{ env.dataSource === 'mock' ? 'Mock' : 'Live' }}
            </el-dropdown-item>
            <el-dropdown-item command="/admin/profile" divided>个人中心</el-dropdown-item>
            <el-dropdown-item command="/admin/profile">账号设置</el-dropdown-item>
            <el-dropdown-item command="/" divided>前往公众端</el-dropdown-item>
            <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </header>
</template>

<style scoped>
.admin-topbar {
  height: 64px;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 0 20px;
  position: sticky;
  top: 0;
  z-index: 20;
}

.admin-topbar__left,
.admin-topbar__right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.topbar-icon-btn {
  width: 34px;
  height: 34px;
  border: 0;
  background: transparent;
  color: #606266;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 7px;
}

.topbar-icon-btn:hover {
  background: #f5f7fa;
  color: #409eff;
}

.topbar-search {
  width: 240px;
}

.topbar-bell {
  position: relative;
}

.topbar-divider {
  width: 1px;
  height: 22px;
  background: #ebeef5;
}

.topbar-user {
  border: 0;
  background: transparent;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  border-radius: 8px;
  cursor: pointer;
  color: #303133;
}

.topbar-user:hover {
  background: #f5f7fa;
}

.topbar-user__avatar {
  background: #409eff;
  flex-shrink: 0;
}

.topbar-user__text {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  line-height: 1.25;
}

.topbar-user__text strong {
  font-size: 13px;
  font-weight: 600;
}

.topbar-user__text small {
  color: #909399;
  font-size: 11px;
}

@media (max-width: 900px) {
  .topbar-search {
    display: none;
  }

  .topbar-user__text {
    display: none;
  }

  .admin-topbar {
    padding: 0 14px;
  }
}

@media (max-width: 520px) {
  .admin-topbar__left :deep(.el-breadcrumb) {
    display: none;
  }
}
</style>