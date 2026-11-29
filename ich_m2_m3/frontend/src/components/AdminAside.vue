<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppIcon from './AppIcon.vue'
import { useAuthStore } from '@/stores/auth'

defineProps({
  collapsed: { type: Boolean, default: false }
})

const emit = defineEmits(['navigate'])
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const groups = [
  {
    title: '概览',
    items: [
      { label: '工作台', icon: 'home', to: '/admin/dashboard', roles: ['sysadmin', 'admin', 'manager'] }
    ]
  },
  {
    title: '项目管理',
    items: [
      { label: '项目库', icon: 'folder', to: '/admin/projects', roles: ['sysadmin', 'admin', 'manager'] },
      { label: '新建项目', icon: 'document', to: '/admin/projects/new', roles: ['sysadmin', 'admin', 'manager'] },
      { label: '审核工作台', icon: 'review', to: '/admin/review', roles: ['sysadmin', 'admin'] },
      { label: '归档管理', icon: 'archive', to: '/admin/archive', roles: ['sysadmin', 'admin'] }
    ]
  },
  {
    title: '认证与分类',
    items: [
      { label: '项目认证', icon: 'trophy', to: '/admin/certifications', roles: ['sysadmin', 'admin'] },
      { label: '分类体系', icon: 'collection', to: '/admin/taxonomy', roles: ['sysadmin', 'admin'] }
    ]
  },
  {
    title: 'AI 知识库',
    items: [{ label: '知识库与日志', icon: 'magic', to: '/admin/ai', roles: ['sysadmin', 'admin'] }]
  },
  {
    title: '系统',
    items: [
      { label: '用户管理', icon: 'users', to: '/admin/users', roles: ['sysadmin', 'admin'] },
      { label: '系统运维', icon: 'monitor', to: '/admin/ops', roles: ['sysadmin'] },
      { label: '个人中心', icon: 'user', to: '/admin/profile', roles: ['sysadmin', 'admin', 'manager'] }
    ]
  },
]

const visibleGroups = computed(() =>
  groups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => item.roles.includes(auth.role))
    }))
    .filter((group) => group.items.length)
)

const activePath = computed(() => {
  if (route.path.startsWith('/admin/projects/new')) return '/admin/projects/new'
  if (/^\/admin\/projects\/\d+\/edit/.test(route.path)) return '/admin/projects'
  if (route.path.startsWith('/admin/projects')) return '/admin/projects'
  if (route.path.startsWith('/admin/ai')) return '/admin/ai'
  return route.path
})

function go(path) {
  router.push(path)
  emit('navigate')
}
</script>

<template>
  <aside class="admin-aside" :class="{ 'is-collapsed': collapsed }">
    <router-link class="admin-aside__brand" to="/admin/dashboard" @click="emit('navigate')">
      <span class="admin-aside__logo">非</span>
      <span v-show="!collapsed" class="admin-aside__brand-text">
        <strong>非遗数字化平台</strong>
        <small>MANAGEMENT CONSOLE</small>
      </span>
    </router-link>

    <el-scrollbar class="admin-aside__scroll">
      <nav class="admin-menu" aria-label="后台导航">
        <div v-for="group in visibleGroups" :key="group.title" class="admin-menu__group">
          <div v-show="!collapsed" class="admin-menu__title">{{ group.title }}</div>
          <button
            v-for="item in group.items"
            :key="item.to"
            type="button"
            class="admin-menu__item"
            :class="{ 'is-active': activePath === item.to }"
            :title="collapsed ? item.label : undefined"
            @click="go(item.to)"
          >
            <AppIcon :name="item.icon" :size="18" />
            <span v-show="!collapsed">{{ item.label }}</span>
          </button>
        </div>
      </nav>
    </el-scrollbar>

    <div v-show="!collapsed" class="admin-aside__foot">
      <span class="status-dot"></span>
      <span>系统运行正常 · v1.2</span>
    </div>
  </aside>
</template>

<style scoped>
.admin-aside {
  width: 240px;
  height: 100vh;
  background: #fff;
  border-right: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  transition: width 0.2s ease;
}

.admin-aside.is-collapsed {
  width: 72px;
}

.admin-aside__brand {
  height: 64px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 18px;
  border-bottom: 1px solid #f2f3f5;
  color: #303133;
  overflow: hidden;
  flex-shrink: 0;
}

.admin-aside__logo {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  background: #409eff;
  color: #fff;
  font-weight: 700;
  flex-shrink: 0;
}

.admin-aside__brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
  white-space: nowrap;
}

.admin-aside__brand-text strong {
  font-size: 14px;
}

.admin-aside__brand-text small {
  color: #a8abb2;
  font-size: 8px;
  letter-spacing: 1px;
  margin-top: 2px;
}

.admin-aside__scroll {
  flex: 1;
}

.admin-menu {
  padding: 12px 10px 20px;
}

.admin-menu__group + .admin-menu__group {
  margin-top: 10px;
}

.admin-menu__title {
  color: #a8abb2;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 1px;
  padding: 8px 10px 6px;
}

.admin-menu__item {
  width: 100%;
  border: 0;
  background: transparent;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 7px;
  color: #606266;
  font-size: 14px;
  cursor: pointer;
  text-align: left;
  transition: background 0.15s ease, color 0.15s ease;
  white-space: nowrap;
}

.admin-menu__item:hover {
  background: #f5f7fa;
  color: #409eff;
}

.admin-menu__item.is-active {
  background: #ecf5ff;
  color: #409eff;
  font-weight: 600;
}

.admin-aside.is-collapsed .admin-menu__item {
  justify-content: center;
  padding: 11px 0;
}

.admin-aside__foot {
  padding: 14px 18px;
  border-top: 1px solid #f2f3f5;
  color: #909399;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 7px;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #67c23a;
  box-shadow: 0 0 0 3px rgba(103, 194, 58, 0.14);
}

@media (max-width: 900px) {
  .admin-aside {
    width: 240px;
    height: auto;
    border-right: 0;
  }
}
</style>