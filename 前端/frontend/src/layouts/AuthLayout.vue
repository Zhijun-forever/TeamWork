<script setup>
import AppIcon from '@/components/AppIcon.vue'

const year = new Date().getFullYear()
</script>

<template>
  <div class="auth-page">
    <aside class="auth-aside">
      <router-link class="auth-aside__brand site-brand" to="/">
        <span class="site-brand__logo">非</span>
        <span class="site-brand__name">非遗数字化平台</span>
      </router-link>

      <div class="auth-aside__content">
        <h1 class="auth-aside__title">让项目资料<br />可追溯、可检索、可对话</h1>
        <p class="auth-aside__desc">
          面向省市级非遗保护中心、项目保护单位与公众的轻量平台。
          四类角色、六个模块，项目从草稿到归档全程留痕。
        </p>
        <div class="auth-features">
          <div class="auth-feature">
            <span class="auth-feature__icon"><AppIcon name="layers" :size="16" /></span>
            <div>
              <div class="auth-feature__title">全生命周期管理</div>
              <div class="auth-feature__desc">草稿 → 待审核 → 发布 / 驳回 → 归档，状态迁移有审计记录。</div>
            </div>
          </div>
          <div class="auth-feature">
            <span class="auth-feature__icon"><AppIcon name="filter" :size="16" /></span>
            <div>
              <div class="auth-feature__title">分类检索与 AI 问答</div>
              <div class="auth-feature__desc">地区树、十大门类、标签组合筛选；回答带引用来源。</div>
            </div>
          </div>
          <div class="auth-feature">
            <span class="auth-feature__icon"><AppIcon name="shield" :size="16" /></span>
            <div>
              <div class="auth-feature__title">四类角色与项目认证</div>
              <div class="auth-feature__desc">服务端逐路由鉴权，管理者只维护自己认证的项目。</div>
            </div>
          </div>
        </div>
      </div>

      <p class="auth-aside__foot">© {{ year }} 非遗数字化管理平台 · 数据来自公开名录与项目保护单位资料</p>
    </aside>

    <main class="auth-main">
      <router-link class="auth-mobile-brand site-brand" to="/">
        <span class="site-brand__logo">非</span>
        <span class="site-brand__name">非遗数字化平台</span>
      </router-link>
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.auth-page {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  min-height: 100vh;
  background: #fff;
}

.auth-aside {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  overflow: hidden;
  padding: 48px;
  background:
    radial-gradient(560px 320px at 80% 12%, rgba(64, 158, 255, 0.22), transparent 65%),
    linear-gradient(145deg, #eaf4ff 0%, #f7fbff 58%, #ffffff 100%);
}

.auth-aside::after {
  content: "非";
  position: absolute;
  right: -40px;
  bottom: -90px;
  color: rgba(64, 158, 255, 0.06);
  font-size: 360px;
  font-weight: 600;
  line-height: 1;
  pointer-events: none;
}

.auth-aside__brand {
  display: flex;
  align-items: center;
  gap: 10px;
  position: relative;
  z-index: 1;
  color: #303133;
  flex: none;
}

.site-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: none;
}

.site-brand__logo {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border-radius: 7px;
  background: #409eff;
  color: #fff;
  font-size: 15px;
  font-weight: 600;
}

.site-brand__name {
  color: #303133;
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
}

.auth-aside__content {
  position: relative;
  z-index: 1;
  max-width: 440px;
}

.auth-aside__title {
  color: #303133;
  font-size: 34px;
  font-weight: 600;
  line-height: 1.4;
  letter-spacing: -0.8px;
}

.auth-aside__desc {
  margin-top: 14px;
  color: #606266;
  font-size: 14px;
  line-height: 1.9;
}

.auth-features {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-top: 28px;
}

.auth-feature {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.auth-feature__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 6px;
  background: #fff;
  color: #409eff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  flex: none;
}

.auth-feature__title {
  color: #303133;
  font-size: 13px;
  font-weight: 500;
}

.auth-feature__desc {
  margin-top: 2px;
  color: #909399;
  font-size: 12px;
}

.auth-aside__foot {
  position: relative;
  z-index: 1;
  color: #a8abb2;
  font-size: 11px;
}

.auth-main {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  padding: 40px 24px;
  background: #fff;
}

.auth-mobile-brand {
  display: none;
  margin-bottom: 26px;
}

@media (max-width: 992px) {
  .auth-page {
    grid-template-columns: 1fr;
  }

  .auth-aside {
    display: none;
  }

  .auth-main {
    min-height: 100vh;
  }

  .auth-mobile-brand {
    display: flex;
  }
}

@media (max-width: 520px) {
  .auth-main {
    padding: 28px 18px;
  }
}
</style>