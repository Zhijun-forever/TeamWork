<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'

const keyword = ref('')

const faqs = [
  {
    group: '快速开始',
    question: '如何浏览项目库？',
    answer: '在顶部导航进入「项目库」，可按关键词、地区、门类、级别筛选，点击卡片查看项目详情、历史渊源、保护与传承和影像资料。'
  },
  {
    group: '快速开始',
    question: '如何找到某个地区的非遗项目？',
    answer: '进入「项目库」，在地区筛选器中选择省份；也可以直接点击首页地区标签。项目库支持按地区、门类、级别和关键词筛选。'
  },
  {
    group: '账号',
    question: '忘记密码怎么办？',
    answer: '当前版本请联系系统管理员重置密码。正式环境将提供绑定邮箱验证与密码重置链接。'
  },
  {
    group: '账号',
    question: '注册后为什么不能编辑项目？',
    answer: '项目管理者需要先对具体项目提交认证申请，管理员审批通过后才能编辑该项目。普通用户只能浏览公开项目与使用 AI 问答。'
  },
  {
    group: '项目',
    question: '项目状态有哪些？',
    answer: '项目状态包括草稿、待审核、已发布、已驳回、已归档。管理者提交后进入待审核，管理员审核通过后发布；已发布项目可以归档，归档后只读。'
  },
  {
    group: '项目',
    question: '为什么有些项目没有图片？',
    answer: '项目图片来自公开图集；没有可用图片的项目会显示文字封面，详情页保留资料来源链接。'
  },
  {
    group: '审核归档',
    question: '驳回后如何重新提交？',
    answer: '项目管理者在「项目库」打开被驳回项目，补充材料后点击「重新提交审核」。审核意见会保留在项目详情中。'
  },
  {
    group: '审核归档',
    question: '归档项目还能修改吗？',
    answer: '归档项目默认只读。项目管理者可以提交修改申请，管理员审批通过后恢复编辑权限。'
  },
  {
    group: 'AI',
    question: 'AI 问答可以问什么？',
    answer: '可以问公开项目、地区、门类、项目对比等问题。AI 仅使用平台已发布的公开语料，回答附引用来源；超出范围的问题会明确拒绝。'
  },
  {
    group: 'AI',
    question: '每天可以问多少次？',
    answer: '登录用户每人每天 15 次，管理员与系统管理员同样受限。额度按自然日重置。'
  },
  {
    group: '角色权限',
    question: '四类角色分别能做什么？',
    answer: '普通用户浏览公开项目与 AI 问答；项目管理者维护自己认证的项目；管理员负责审核、归档、认证、用户与分类；系统管理员额外负责运维、备份与 AI 索引重建。'
  },
  {
    group: '角色权限',
    question: '为什么我看不到某些菜单？',
    answer: '侧栏按角色过滤，未登录或角色不符时不会显示。即使直接输入地址，服务端也会再次校验并返回 403。'
  },
  {
    group: '联系支持',
    question: '遇到数据或接口问题怎么办？',
    answer: '请记录页面路径、操作时间与错误提示，联系系统管理员处理。生产环境会提供工单入口与支持邮箱。'
  }
]

const filtered = computed(() => {
  const q = keyword.value.trim().toLowerCase()
  if (!q) return faqs
  return faqs.filter((item) => `${item.group}${item.question}${item.answer}`.toLowerCase().includes(q))
})

const grouped = computed(() => {
  const map = new Map()
  filtered.value.forEach((item) => {
    if (!map.has(item.group)) map.set(item.group, [])
    map.get(item.group).push(item)
  })
  return Array.from(map.entries()).map(([group, items]) => ({ group, items }))
})
</script>

<template>
  <div class="page-section help-page">
    <div class="container">
      <div class="help-hero">
        <div>
          <span class="help-badge"><AppIcon name="help" :size="15" /> 帮助中心</span>
          <h1>使用非遗数字化平台</h1>
          <p>从账号、项目到审核、归档和 AI 问答，这里汇总常见问题与操作路径。</p>
        </div>
        <el-input v-model="keyword" size="large" placeholder="搜索问题，例如：驳回、认证、AI 额度" clearable>
          <template #prefix><AppIcon name="search" :size="17" /></template>
        </el-input>
      </div>

      <div class="help-quick">
        <router-link to="/projects" class="help-quick__item">
          <AppIcon name="folder" :size="20" />
          <strong>浏览项目</strong>
          <small>按地区、门类、级别筛选</small>
        </router-link>
        <router-link to="/projects" class="help-quick__item">
          <AppIcon name="folder" :size="20" />
          <strong>浏览项目</strong>
          <small>按地区、门类、级别筛选</small>
        </router-link>
        <router-link to="/register" class="help-quick__item">
          <AppIcon name="user" :size="20" />
          <strong>注册账号</strong>
          <small>普通用户 / 项目管理者</small>
        </router-link>
        <router-link to="/ai" class="help-quick__item">
          <AppIcon name="magic" :size="20" />
          <strong>AI 问答</strong>
          <small>带引用的非遗知识问答</small>
        </router-link>
      </div>

      <div v-if="grouped.length" class="help-sections">
        <section v-for="section in grouped" :key="section.group" class="help-section">
          <h2>{{ section.group }}</h2>
          <el-collapse>
            <el-collapse-item v-for="item in section.items" :key="item.question" :title="item.question">
              <p>{{ item.answer }}</p>
            </el-collapse-item>
          </el-collapse>
        </section>
      </div>
      <el-empty v-else description="没有找到匹配的问题" />
    </div>
  </div>
</template>

<style scoped>
.help-page {
  background: #f8fafc;
  min-height: 70vh;
}

.help-hero {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 14px;
  padding: 28px;
}

.help-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  background: #ecf5ff;
  color: #337ecc;
  font-size: 12px;
}

.help-hero h1 {
  margin-top: 10px;
  font-size: 30px;
  letter-spacing: -0.6px;
}

.help-hero p {
  margin-top: 6px;
  color: #909399;
  font-size: 13px;
}

.help-hero :deep(.el-input) {
  width: 360px;
}

.help-quick {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.help-quick__item {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  padding: 16px;
  color: #303133;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.help-quick__item :deep(.el-icon) {
  color: #409eff;
}

.help-quick__item strong {
  margin-top: 6px;
  font-size: 14px;
}

.help-quick__item small {
  color: #909399;
  font-size: 12px;
}

.help-quick__item:hover {
  border-color: #c6e2ff;
  color: #303133;
}

.help-sections {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin-top: 18px;
}

.help-section {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  padding: 18px 20px;
}

.help-section h2 {
  font-size: 16px;
  margin-bottom: 8px;
}

.help-section :deep(.el-collapse) {
  border-top: 0;
}

.help-section :deep(.el-collapse-item__header) {
  font-size: 13px;
  color: #303133;
}

.help-section p {
  color: #606266;
  font-size: 13px;
  line-height: 1.9;
}

@media (max-width: 900px) {
  .help-hero {
    align-items: flex-start;
    flex-direction: column;
  }

  .help-hero :deep(.el-input) {
    width: 100%;
  }

  .help-quick {
    grid-template-columns: repeat(2, 1fr);
  }

  .help-sections {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 520px) {
  .help-quick {
    grid-template-columns: 1fr;
  }

  .help-hero {
    padding: 20px;
  }
}
</style>