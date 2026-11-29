import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const PublicLayout = () => import('@/layouts/PublicLayout.vue')
const AdminLayout = () => import('@/layouts/AdminLayout.vue')
const AuthLayout = () => import('@/layouts/AuthLayout.vue')

const routes = [
  {
    path: '/',
    component: PublicLayout,
    children: [
      {
        path: '',
        name: 'home',
        component: () => import('@/views/public/HomeView.vue'),
        meta: { title: '首页' }
      },
      {
        path: 'projects',
        name: 'projects',
        component: () => import('@/views/public/ProjectsView.vue'),
        meta: { title: '项目库' }
      },
      {
        path: 'projects/:id(\\d+)',
        name: 'project-detail',
        component: () => import('@/views/public/ProjectDetailView.vue'),
        meta: { title: '项目详情' }
      },
      {
        path: 'ai',
        name: 'ai',
        component: () => import('@/views/public/AiView.vue'),
        meta: { title: 'AI 问答' }
      },
      {
        path: 'help',
        name: 'help',
        component: () => import('@/views/public/HelpView.vue'),
        meta: { title: '帮助中心' }
      },
      {
        path: 'terms',
        name: 'terms',
        component: () => import('@/views/public/LegalView.vue'),
        meta: { title: '用户协议' }
      },
      {
        path: 'privacy',
        name: 'privacy',
        component: () => import('@/views/public/LegalView.vue'),
        meta: { title: '隐私说明' }
      }
    ]
  },
  {
    path: '/',
    component: AuthLayout,
    children: [
      {
        path: 'login',
        name: 'login',
        component: () => import('@/views/public/LoginView.vue'),
        meta: { title: '登录', guestOnly: true }
      },
      {
        path: 'register',
        name: 'register',
        component: () => import('@/views/public/RegisterView.vue'),
        meta: { title: '注册', guestOnly: true }
      }
    ]
  },
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      {
        path: 'dashboard',
        name: 'admin-dashboard',
        component: () => import('@/views/admin/DashboardView.vue'),
        meta: { title: '工作台', roles: ['sysadmin', 'admin', 'manager'] }
      },
      {
        path: 'projects',
        name: 'admin-projects',
        component: () => import('@/views/admin/AdminProjectsView.vue'),
        meta: { title: '项目库', roles: ['sysadmin', 'admin', 'manager'] }
      },
      {
        path: 'projects/new',
        name: 'project-new',
        component: () => import('@/views/admin/ProjectFormView.vue'),
        meta: { title: '新建项目', roles: ['sysadmin', 'admin', 'manager'] }
      },
      {
        path: 'projects/:id(\\d+)/edit',
        name: 'project-edit',
        component: () => import('@/views/admin/ProjectFormView.vue'),
        meta: { title: '编辑项目', roles: ['sysadmin', 'admin', 'manager'] }
      },
      {
        path: 'review',
        name: 'review',
        component: () => import('@/views/admin/ReviewView.vue'),
        meta: { title: '审核工作台', roles: ['sysadmin', 'admin'] }
      },
      {
        path: 'archive',
        name: 'archive',
        component: () => import('@/views/admin/ArchiveView.vue'),
        meta: { title: '归档管理', roles: ['sysadmin', 'admin'] }
      },
      {
        path: 'certifications',
        name: 'certifications',
        component: () => import('@/views/admin/CertificationsView.vue'),
        meta: { title: '项目认证', roles: ['sysadmin', 'admin'] }
      },
      {
        path: 'users',
        name: 'users',
        component: () => import('@/views/admin/UsersView.vue'),
        meta: { title: '用户管理', roles: ['sysadmin', 'admin'] }
      },
      {
        path: 'taxonomy',
        name: 'taxonomy',
        component: () => import('@/views/admin/TaxonomyView.vue'),
        meta: { title: '分类体系', roles: ['sysadmin', 'admin'] }
      },
      {
        path: 'ai',
        name: 'admin-ai',
        component: () => import('@/views/admin/AdminAiView.vue'),
        meta: { title: 'AI 知识库', roles: ['sysadmin', 'admin'] }
      },
      {
        path: 'ops',
        name: 'ops',
        component: () => import('@/views/admin/OpsView.vue'),
        meta: { title: '系统运维', roles: ['sysadmin'] }
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/views/admin/ProfileView.vue'),
        meta: { title: '个人中心', roles: ['sysadmin', 'admin', 'manager'] }
      },
    ]
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('@/views/error/ForbiddenView.vue'),
    meta: { title: '无权限' }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/error/NotFoundView.vue'),
    meta: { title: '页面不存在' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    return { top: 0 }
  }
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  if (to.meta.requiresAuth) {
    await auth.fetchMe()
    if (!auth.isLoggedIn) {
      return { name: 'login', query: { redirect: to.fullPath } }
    }
    if (to.meta.roles && !to.meta.roles.includes(auth.role)) {
      return { name: 'forbidden' }
    }
  }

  if (to.meta.guestOnly) {
    await auth.fetchMe()
    if (auth.isLoggedIn) return auth.homePath
  }

  return true
})

router.afterEach((to) => {
  const appName = import.meta.env.VITE_APP_NAME || '非遗数字化管理平台'
  document.title = to.meta.title ? `${to.meta.title} · ${appName}` : appName
})

export default router