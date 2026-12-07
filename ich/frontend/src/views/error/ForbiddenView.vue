<script setup>
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'

const router = useRouter()
</script>

<template>
  <div class="error-page">
    <div class="error-card">
      <div class="error-code">403</div>
      <h1>当前角色无权访问</h1>
      <p>该页面需要更高的账号权限。请确认账号角色，或联系系统管理员调整权限。</p>
      <div class="error-actions">
        <el-button @click="router.back()">返回上一页</el-button>
        <el-button type="primary" @click="router.push('/')">回到首页</el-button>
      </div>
      <div class="error-hint"><AppIcon name="shield" :size="14" /> 权限由服务端逐路由校验，前端隐藏菜单不等于授权。</div>
    </div>
  </div>
</template>

<style scoped>
.error-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 24px;
  background: radial-gradient(circle at 50% 0%, #ecf5ff, #f8fafc 60%);
}

.error-card {
  width: min(560px, 100%);
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 16px;
  padding: 40px;
  text-align: center;
  box-shadow: 0 20px 60px rgba(31, 95, 168, 0.08);
}

.error-code {
  font-size: 64px;
  font-weight: 800;
  line-height: 1;
  color: #409eff;
  letter-spacing: -2px;
}

.error-card h1 {
  margin-top: 14px;
  font-size: 24px;
}

.error-card p {
  margin-top: 8px;
  color: #909399;
  font-size: 13px;
  line-height: 1.8;
}

.error-actions {
  display: flex;
  justify-content: center;
  gap: 10px;
  margin-top: 24px;
}

.error-hint {
  margin-top: 22px;
  padding-top: 14px;
  border-top: 1px dashed #ebeef5;
  color: #a8abb2;
  font-size: 11px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

@media (max-width: 520px) {
  .error-card {
    padding: 28px 20px;
  }
}
</style>