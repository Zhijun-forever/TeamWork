<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from './AppIcon.vue'
import { useAuthStore } from '@/stores/auth'
import { ROLE_LABELS } from '@/utils/constants'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const keyword = ref('')
const drawerOpen = ref(false)
const navItems = [
  { label: '首页', to: '/', name: 'home' },
  { label: '项目库', to: '/projects', name: 'projects' },
  { label: 'AI 问答', to: '/ai', name: 'ai' },
  { label: '帮助中心', to: '/help', name: 'help' }
]

const isStaff = computed(() => ['sysadmin', 'admin', 'manager'].includes(auth.role))

function isActive(item) {
  if (item.name === 'home') return route.name === 'home'
  return route.path.startsWith(item.to)
}

function submitSearch() {
  const q = keyword.value.trim()
  if (!q) {
    ElMessage.warning('请输入搜索关键词')
    return
  }
  drawerOpen.value = false
  router.push({ name: 'projects', query: { q } })
}

async function handleCommand(command) {
  if (command === 'logout') {
    await auth.logout()
    ElMessage.success('已退出登录')
    router.push('/')
    return
  }
  if (command) router.push(command)
}
</script>

<template>
  <header class="site-header">
    <div class="container site-header__inner">
      <router-link class="site-brand" to="/">
        <span class="site-brand__logo">非</span>
        <span class="site-brand__text">
          <strong>非遗数字化平台</strong>
          <small>INTANGIBLE HERITAGE</small>
        </span>
      </router-link>

      <nav class="site-nav" aria-label="主导航">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="site-nav__item"
          :class="{ 'is-active': isActive(item) }"
        >
          {{ item.label }}
        </router-link>
      </nav>

      <div class="site-header__right">
        <form class="site-search" role="search" @submit.prevent="submitSearch">
          <el-input v-model="keyword" placeholder="搜索项目、地区、门类" clearable>
            <template #prefix><AppIcon name="search" :size="16" /></template>
          </el-input>
        </form>

        <template v-if="auth.isLoggedIn">
          <el-dropdown trigger="click" @command="handleCommand">
            <button class="site-user" type="button">
              <el-avatar :size="32" class="site-user__avatar">
                {{ auth.displayName.slice(0, 1) }}
              </el-avatar>
              <span class="site-user__name">{{ auth.displayName }}</span>
              <AppIcon name="chevronDown" :size="14" />
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  {{ ROLE_LABELS[auth.role] || auth.role }}
                </el-dropdown-item>
                <el-dropdown-item v-if="isStaff" command="/admin/dashboard" divided>
                  管理后台
                </el-dropdown-item>
                <el-dropdown-item command="/admin/profile">个人中心</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        <template v-else>
          <router-link to="/login" class="site-header__login">登录</router-link>
          <router-link to="/register">
            <el-button type="primary">注册</el-button>
          </router-link>
        </template>

        <button class="site-header__menu" type="button" aria-label="打开菜单" @click="drawerOpen = true">
          <AppIcon name="menu" :size="22" />
        </button>
      </div>
    </div>

    <el-drawer v-model="drawerOpen" direction="rtl" size="280px" title="导航">
      <form class="drawer-search" role="search" @submit.prevent="submitSearch">
        <el-input v-model="keyword" placeholder="搜索项目、地区、门类" clearable>
          <template #prefix><AppIcon name="search" :size="16" /></template>
        </el-input>
      </form>
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        class="drawer-nav__item"
        :class="{ 'is-active': isActive(item) }"
        @click="drawerOpen = false"
      >
        {{ item.label }}
      </router-link>
      <div class="drawer-nav__account">
        <template v-if="auth.isLoggedIn">
          <div class="drawer-account__name">{{ auth.displayName }} · {{ ROLE_LABELS[auth.role] }}</div>
          <el-button v-if="isStaff" class="mt-8" @click="drawerOpen = false; router.push('/admin/dashboard')">
            管理后台
          </el-button>
          <el-button class="mt-8" type="danger" plain @click="handleCommand('logout'); drawerOpen = false">
            退出登录
          </el-button>
        </template>
        <template v-else>
          <router-link to="/login" @click="drawerOpen = false"><el-button>登录</el-button></router-link>
          <router-link to="/register" @click="drawerOpen = false"><el-button type="primary">注册</el-button></router-link>
        </template>
      </div>
    </el-drawer>
  </header>
</template>

<style scoped>
.site-header {
  position: sticky;
  top: 0;
  z-index: 30;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid #ebeef5;
}

.site-header__inner {
  height: 64px;
  display: flex;
  align-items: center;
  gap: 28px;
}

.site-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: #303133;
  flex-shrink: 0;
}

.site-brand__logo {
  width: 36px;
  height: 36px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #409eff, #337ecc);
  color: #fff;
  font-weight: 700;
  font-size: 18px;
}

.site-brand__text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.site-brand__text strong {
  font-size: 16px;
  letter-spacing: 0.2px;
}

.site-brand__text small {
  color: #a8abb2;
  font-size: 9px;
  letter-spacing: 1.2px;
}

.site-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  flex: 1;
  min-width: 0;
}

.site-nav__item {
  padding: 7px 12px;
  border-radius: 6px;
  color: #606266;
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
}

.site-nav__item:hover {
  background: #f5f7fa;
  color: #409eff;
}

.site-nav__item.is-active {
  background: #ecf5ff;
  color: #409eff;
}

.site-header__right {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.site-search {
  width: 220px;
}

.site-header__login {
  color: #606266;
  font-size: 14px;
  font-weight: 500;
}

.site-user {
  border: 0;
  background: transparent;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: #303133;
  padding: 3px 6px;
  border-radius: 8px;
}

.site-user:hover {
  background: #f5f7fa;
}

.site-user__avatar {
  background: #409eff;
  font-size: 14px;
}

.site-user__name {
  max-width: 96px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
}

.site-header__menu {
  display: none;
  border: 0;
  background: transparent;
  color: #303133;
  padding: 6px;
  border-radius: 6px;
}

.drawer-search {
  margin-bottom: 16px;
}

.drawer-nav__item {
  display: block;
  padding: 12px 10px;
  border-radius: 8px;
  color: #303133;
  font-size: 15px;
}

.drawer-nav__item.is-active {
  background: #ecf5ff;
  color: #409eff;
  font-weight: 600;
}

.drawer-nav__account {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.drawer-account__name {
  color: #606266;
  font-size: 13px;
}

@media (max-width: 1080px) {
  .site-search {
    width: 170px;
  }

  .site-nav {
    gap: 0;
  }

  .site-nav__item {
    padding: 7px 8px;
  }
}

@media (max-width: 860px) {
  .site-nav,
  .site-search {
    display: none;
  }

  .site-header__menu {
    display: inline-flex;
  }

  .site-header__inner {
    justify-content: space-between;
    gap: 12px;
  }

  .site-header__right {
    margin-left: auto;
  }
}

@media (max-width: 520px) {
  .site-brand__text small {
    display: none;
  }

  .site-header__login {
    display: none;
  }
}
</style>