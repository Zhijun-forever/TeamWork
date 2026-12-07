<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const isPrivacy = computed(() => route.name === 'privacy')

const sections = computed(() =>
  isPrivacy.value
    ? [
        {
          title: '我们收集哪些信息',
          body: '账号注册时收集用户名、姓名/显示名、邮箱与密码哈希；使用过程中记录登录时间、操作审计与必要的安全日志。项目资料中的联系人信息仅用于审核与保护单位联络。'
        },
        {
          title: '信息如何使用',
          body: '用于账号登录、项目审核、认证审批、审核反馈、安全审计与平台运行统计。不会将个人信息用于与平台服务无关的营销用途。'
        },
        {
          title: '信息如何保存',
          body: '密码使用 Werkzeug 哈希保存，不保存明文；会话使用 HttpOnly Cookie；审计日志只增不改。数据保存期限与删除规则由运营主体在正式上线前确定并公示。'
        },
        {
          title: '你的权利',
          body: '你可以申请查询、更正或删除个人信息，撤回授权，或注销账号。注销后账号做软删除与匿名化处理，法律法规要求保留的审计记录除外。'
        },
        {
          title: '联系我们',
          body: '正式上线前需补充运营主体名称、联系邮箱、联系电话与 ICP/公安备案号。'
        }
      ]
    : [
        {
          title: '服务说明',
          body: '本平台面向非遗保护中心、项目保护单位与公众，提供项目展示、项目检索、项目认证、审核归档与 AI 问答服务。平台内容以公开名录与保护单位公开材料为基础。'
        },
        {
          title: '账号与权限',
          body: '用户应妥善保管账号密码，不得出借账号。项目管理者只能维护经认证的项目；管理员与系统管理员的权限按角色分配，所有关键操作写入审计日志。'
        },
        {
          title: '内容规范',
          body: '上传或提交的内容不得侵犯他人著作权、肖像权或其他合法权益。图片、文字应标注来源与许可；平台有权对违规内容下架并保留处理记录。'
        },
        {
          title: 'AI 问答',
          body: 'AI 回答基于平台公开语料生成，仅供参考，不构成行政认定或学术结论。引用来源可点击核对，资料不足时平台会明确说明。'
        },
        {
          title: '免责与变更',
          body: '因网络、模型服务或不可抗力导致的中断，平台将尽力恢复但不承担超出法律规定的责任。协议变更会在平台公示，继续使用视为接受变更。'
        }
      ]
)
</script>

<template>
  <div class="page-section legal-page">
    <div class="container legal-container">
      <el-alert
        title="上线前请由运营主体补充并法务审核"
        type="warning"
        :closable="false"
        show-icon
        class="mb-16"
      >
        本页为可维护的协议模板，正式发布前需替换运营主体、联系方式、备案号，并按实际数据处理流程补充条款。
      </el-alert>

      <h1 class="page-title">{{ isPrivacy ? '隐私说明' : '用户协议' }}</h1>
      <p class="page-subtitle">最近更新：2026-11 · 适用于非遗数字化管理平台</p>

      <el-card class="legal-card" shadow="never">
        <section v-for="(section, index) in sections" :key="section.title">
          <h2>{{ index + 1 }}. {{ section.title }}</h2>
          <p>{{ section.body }}</p>
        </section>
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.legal-page {
  background: #f8fafc;
  min-height: 70vh;
}

.legal-container {
  max-width: 900px;
}

.legal-card {
  margin-top: 20px;
}

.legal-card :deep(.el-card__body) {
  padding: 28px 32px;
}

.legal-card section + section {
  margin-top: 22px;
  padding-top: 20px;
  border-top: 1px solid #f2f3f5;
}

.legal-card h2 {
  font-size: 17px;
  margin-bottom: 8px;
}

.legal-card p {
  color: #606266;
  font-size: 14px;
  line-height: 1.95;
}

@media (max-width: 620px) {
  .legal-card :deep(.el-card__body) {
    padding: 20px;
  }
}
</style>