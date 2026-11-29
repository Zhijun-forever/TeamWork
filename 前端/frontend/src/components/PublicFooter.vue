<script setup>
const year = new Date().getFullYear()
const env = window.FEIYI_ENV || {}
const envLabel = env.dev ? `${env.mode} · ${env.dataSource}` : ''
const columns = [
  {
    title: '浏览',
    links: [
      { label: '项目库', to: '/projects' },
      { label: '传统门类', to: '/projects' },
      { label: '帮助中心', to: '/help' },
      { label: 'AI 问答', to: '/ai' }
    ]
  },
  {
    title: '参与',
    links: [
      { label: '注册账号', to: '/register' },
      { label: '项目管理者登录', to: '/login' },
      { label: '申请项目认证', to: '/help' },
      { label: '平台说明', to: '/help' }
    ]
  },
  {
    title: '关于',
    links: [
      { label: '关于平台', to: '/help' },
      { label: '用户协议', to: '/terms' },
      { label: '隐私说明', to: '/privacy' },
      { label: '帮助中心', to: '/help' }
    ]
  }
]
</script>

<template>
  <footer class="site-footer">
    <div class="container site-footer__inner">
      <div class="site-footer__brand">
        <router-link class="site-brand" to="/">
          <span class="site-brand__logo">非</span>
          <span>
            <strong>非遗数字化平台</strong>
            <small>让每一项非遗都被看见、被理解</small>
          </span>
        </router-link>
        <p>
          面向省市级非遗保护中心、项目保护单位与公众的轻量管理平台。项目从创建到归档全程可追溯，
          公众可按地区、门类与标签检索，也能直接向 AI 提问。
        </p>
      </div>
      <div v-for="column in columns" :key="column.title" class="site-footer__col">
        <h4>{{ column.title }}</h4>
        <router-link v-for="link in column.links" :key="link.label" :to="link.to">
          {{ link.label }}
        </router-link>
      </div>
    </div>
    <div class="container site-footer__bottom">
      <span>© {{ year }} 非遗数字化管理平台</span>
      <span>数据来自公开名录与项目保护单位资料 · 图片版权归原作者及原网站所有</span>
      <span v-if="envLabel" class="footer-env">环境：{{ envLabel }} · API：{{ env.apiBaseURL }}</span>
    </div>
  </footer>
</template>

<style scoped>
.site-footer {
  background: #fff;
  border-top: 1px solid #ebeef5;
  margin-top: 48px;
}

.site-footer__inner {
  display: grid;
  grid-template-columns: 1.8fr repeat(3, 1fr);
  gap: 36px;
  padding: 44px 0 32px;
}

.site-footer__brand .site-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: #303133;
}

.site-footer__brand .site-brand__logo {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  background: #409eff;
  color: #fff;
  font-weight: 700;
}

.site-footer__brand strong {
  display: block;
  font-size: 15px;
}

.site-footer__brand small {
  display: block;
  color: #909399;
  font-size: 12px;
  margin-top: 2px;
}

.site-footer__brand p {
  margin-top: 14px;
  color: #909399;
  font-size: 13px;
  line-height: 1.8;
  max-width: 420px;
}

.site-footer__col h4 {
  font-size: 14px;
  margin-bottom: 12px;
  color: #303133;
}

.site-footer__col a {
  display: block;
  color: #909399;
  font-size: 13px;
  padding: 4px 0;
}

.site-footer__col a:hover {
  color: #409eff;
}

.footer-env {
  color: #409eff;
}

.site-footer__bottom {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding: 18px 0 26px;
  border-top: 1px solid #f2f3f5;
  color: #a8abb2;
  font-size: 12px;
}

@media (max-width: 860px) {
  .site-footer__inner {
    grid-template-columns: 1fr 1fr;
  }

  .site-footer__brand {
    grid-column: 1 / -1;
  }
}

@media (max-width: 520px) {
  .site-footer__inner {
    grid-template-columns: 1fr;
  }
}
</style>