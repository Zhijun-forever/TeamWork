<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from '@/components/AppIcon.vue'
import ProjectCard from '@/components/ProjectCard.vue'
import { projectsApi, statsApi } from '@/api'
import { formatNumber } from '@/utils/format'

const router = useRouter()
const loading = ref(true)
const stats = ref(null)
const latest = ref([])
const heroProjects = computed(() => latest.value.slice(0, 3))
const recentProjects = computed(() => latest.value.slice(3, 9))

const categoryIcons = ['reading', 'microphone', 'brush', 'star', 'message', 'trophy', 'picture', 'tools', 'service', 'compass']

onMounted(async () => {
  try {
    const [data, list] = await Promise.all([
      statsApi.get(),
      projectsApi.list({ page: 1, per_page: 9, sort: 'updated_at', order: 'desc' })
    ])
    stats.value = data
    latest.value = list.items?.length ? list.items : data.latest || []
  } catch (error) {
    ElMessage.error(error.message || '首页数据加载失败')
  } finally {
    loading.value = false
  }
})

function goSearch(region) {
  router.push({ name: 'projects', query: { region } })
}
</script>

<template>
  <div class="home-page">
    <section class="hero">
      <div class="container hero__inner">
        <div class="hero__copy">
          <span class="hero__badge"><AppIcon name="shield" :size="15" /> 省市级非遗保护中心</span>
          <h1>让每一项非遗<br />都被看见、<em>被理解</em></h1>
          <p>
            面向非遗保护中心、项目保护单位与公众的轻量数字化平台。项目从草稿到归档全程可追溯，
            公众可按地区、门类与标签检索，也能直接向 AI 提问。
          </p>
          <div class="hero__actions">
            <router-link to="/projects">
              <el-button type="primary" size="large">
                <AppIcon name="folder" :size="17" /> 浏览项目库
              </el-button>
            </router-link>
            <router-link to="/ai">
              <el-button size="large">
                <AppIcon name="magic" :size="17" /> 试试 AI 问答
              </el-button>
            </router-link>
          </div>
          <div class="hero__meta">
            <span><AppIcon name="check" :size="15" /> {{ formatNumber(stats?.projects) }} 个公开项目</span>
            <span><AppIcon name="check" :size="15" /> 十大门类</span>
            <span><AppIcon name="check" :size="15" /> 引用可追溯</span>
          </div>
        </div>

        <aside class="hero-panel" aria-label="平台数据概览">
          <div class="hero-panel__head">
            <span class="hero-panel__title"><AppIcon name="chart" :size="17" /> 平台数据概览</span>
            <span class="hero-panel__live">数据实时统计</span>
          </div>
          <el-skeleton v-if="loading" :rows="4" animated />
          <template v-else-if="stats">
            <div class="hero-stats">
              <div class="hero-stat">
                <strong>{{ formatNumber(stats.projects) }}<small>个</small></strong>
                <span>公开项目</span>
              </div>
              <div class="hero-stat">
                <strong>{{ stats.categories }}<small>类</small></strong>
                <span>非遗门类</span>
              </div>
              <div class="hero-stat">
                <strong>{{ stats.regions }}<small>个</small></strong>
                <span>覆盖地区</span>
              </div>
              <div class="hero-stat">
                <strong>{{ formatNumber(stats.views || 32000) }}<small>次</small></strong>
                <span>累计浏览</span>
              </div>
            </div>
            <div class="hero-panel__list">
              <div class="hero-panel__list-title">最新发布</div>
              <button
                v-for="project in heroProjects"
                :key="project.id"
                type="button"
                class="hero-project"
                @click="router.push(`/projects/${project.id}`)"
              >
                <span class="hero-project__thumb">{{ project.title.slice(0, 1) }}</span>
                <span class="hero-project__text">
                  <strong>{{ project.title }}</strong>
                  <small>{{ project.category }} · {{ project.region }}</small>
                </span>
                <el-tag type="success" effect="light" round size="small">已发布</el-tag>
              </button>
            </div>
          </template>
        </aside>
      </div>
    </section>

    <section class="metric-band">
      <div class="container metric-band__inner">
        <div class="metric">
          <span class="metric__label">收录公开项目</span>
          <strong>{{ formatNumber(stats?.projects) }}</strong>
        </div>
        <div class="metric">
          <span class="metric__label">国家级非遗门类</span>
          <strong>{{ stats?.categories || 10 }}</strong>
        </div>
        <div class="metric">
          <span class="metric__label">省 / 市地区</span>
          <strong>{{ stats?.regions || 33 }}</strong>
        </div>
        <div class="metric">
          <span class="metric__label">累计浏览</span>
          <strong>{{ formatNumber(stats?.views || 0) }}</strong>
        </div>
      </div>
    </section>

    <section class="page-section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>十大门类</h2>
            <p>按照国家级非遗代表性项目名录分类，快速进入感兴趣的门类。</p>
          </div>
          <router-link class="section-more" to="/projects">
            全部项目 <AppIcon name="arrowRight" :size="14" />
          </router-link>
        </div>
        <div class="category-grid">
          <router-link
            v-for="(category, index) in stats?.category_stats || []"
            :key="category.name"
            class="category-card"
            :to="{ name: 'projects', query: { category: category.name } }"
          >
            <span class="category-card__icon"><AppIcon :name="categoryIcons[index % categoryIcons.length]" :size="20" /></span>
            <strong>{{ category.name }}</strong>
            <small>{{ category.project_count }} 个项目</small>
          </router-link>
        </div>
      </div>
    </section>

    <section v-if="recentProjects.length" class="page-section section--soft">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>近期项目</h2>
            <p>从最新更新和公开项目中发现非遗线索。</p>
          </div>
          <router-link class="section-more" to="/projects">
            查看全部 <AppIcon name="arrowRight" :size="14" />
          </router-link>
        </div>
        <el-skeleton v-if="loading" :rows="6" animated />
        <div v-else class="project-grid">
          <ProjectCard v-for="project in recentProjects" :key="project.id" :project="project" />
        </div>
      </div>
    </section>

    <section class="page-section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>按地区浏览</h2>
            <p>覆盖 34 个省级地区，点击进入地区项目。</p>
          </div>
          <router-link class="section-more" to="/projects">
            全部项目 <AppIcon name="arrowRight" :size="14" />
          </router-link>
        </div>
        <div class="region-grid">
          <button
            v-for="region in (stats?.provinces || []).filter((item) => item.name !== '全国').slice(0, 12)"
            :key="region.name"
            type="button"
            class="region-chip"
            @click="goSearch(region.name)"
          >
            {{ region.name }}
            <span>{{ region.project_count }}</span>
          </button>
        </div>
      </div>
    </section>

    <section class="ai-band">
      <div class="container ai-band__inner">
        <div class="ai-band__icon"><AppIcon name="magic" :size="28" /></div>
        <div class="ai-band__copy">
          <h2>把非遗资料变成可对话的知识</h2>
          <p>基于公开项目语料回答地区、门类、项目对比等问题，每条回答附引用来源。</p>
        </div>
        <router-link to="/ai">
          <el-button type="primary" size="large">开始提问</el-button>
        </router-link>
      </div>
    </section>

    <section class="page-section">
      <div class="container">
        <div class="section-head">
          <div>
            <h2>平台能力</h2>
            <p>从项目入库到公众检索，一条可追溯的数字化链路。</p>
          </div>
        </div>
        <div class="capability-grid">
          <el-card shadow="never">
            <AppIcon name="collection" :size="24" />
            <h3>全生命周期管理</h3>
            <p>草稿、待审、发布、驳回、归档，状态迁移统一入口并写入审计记录。</p>
          </el-card>
          <el-card shadow="never">
            <AppIcon name="search" :size="24" />
            <h3>多维检索</h3>
            <p>关键词、地区、门类、级别与标签组合筛选，服务端分页保证大数据量下的稳定体验。</p>
          </el-card>
          <el-card shadow="never">
            <AppIcon name="shield" :size="24" />
            <h3>权限与认证</h3>
            <p>四类角色、项目认证与服务端逐路由校验，管理者只维护自己认证的项目。</p>
          </el-card>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hero {
  padding: 64px 0 40px;
  background:
    radial-gradient(circle at 92% 8%, rgba(64, 158, 255, 0.12), transparent 30%),
    linear-gradient(180deg, #f8fbff 0%, #ffffff 72%);
}

.hero__inner {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(380px, 0.9fr);
  gap: 56px;
  align-items: center;
}

.hero__badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: 999px;
  background: #ecf5ff;
  color: #337ecc;
  font-size: 12px;
  font-weight: 500;
}

.hero h1 {
  margin-top: 18px;
  font-size: clamp(36px, 4.4vw, 56px);
  line-height: 1.18;
  letter-spacing: -1.6px;
  font-weight: 750;
}

.hero h1 em {
  color: #409eff;
  font-style: normal;
}

.hero__copy > p {
  margin-top: 18px;
  max-width: 560px;
  color: #606266;
  font-size: 15px;
  line-height: 1.9;
}

.hero__actions {
  margin-top: 28px;
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.hero__meta {
  margin-top: 26px;
  display: flex;
  gap: 18px;
  flex-wrap: wrap;
  color: #909399;
  font-size: 13px;
}

.hero__meta span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.hero-panel {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 14px;
  padding: 20px;
  box-shadow: 0 18px 50px rgba(31, 95, 168, 0.09);
}

.hero-panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid #f2f3f5;
}

.hero-panel__title {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  font-size: 14px;
}

.hero-panel__live {
  color: #909399;
  font-size: 11px;
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  padding: 18px 0;
}

.hero-stat {
  text-align: center;
}

.hero-stat strong {
  display: block;
  font-size: 22px;
  line-height: 1.2;
  color: #303133;
}

.hero-stat small {
  margin-left: 2px;
  font-size: 11px;
  color: #909399;
  font-weight: 400;
}

.hero-stat span {
  display: block;
  margin-top: 4px;
  color: #909399;
  font-size: 11px;
}

.hero-panel__list {
  border-top: 1px solid #f2f3f5;
  padding-top: 14px;
}

.hero-panel__list-title {
  color: #909399;
  font-size: 12px;
  margin-bottom: 6px;
}

.hero-project {
  width: 100%;
  border: 0;
  background: transparent;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  text-align: left;
  cursor: pointer;
  border-bottom: 1px dashed #f2f3f5;
}

.hero-project:last-child {
  border-bottom: 0;
}

.hero-project__thumb {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  background: #ecf5ff;
  color: #337ecc;
  display: grid;
  place-items: center;
  font-weight: 700;
  flex-shrink: 0;
}

.hero-project__text {
  flex: 1;
  min-width: 0;
}

.hero-project__text strong {
  display: block;
  font-size: 13px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.hero-project__text small {
  display: block;
  color: #909399;
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.metric-band {
  border-top: 1px solid #ebeef5;
  border-bottom: 1px solid #ebeef5;
  background: #fff;
}

.metric-band__inner {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
}

.metric {
  padding: 20px 0;
  text-align: center;
  border-right: 1px solid #f2f3f5;
}

.metric:last-child {
  border-right: 0;
}

.metric__label {
  display: block;
  color: #909399;
  font-size: 12px;
}

.metric strong {
  display: block;
  margin-top: 4px;
  font-size: 28px;
  line-height: 1.2;
}

.section-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 22px;
}

.section-head h2 {
  font-size: 24px;
  letter-spacing: -0.4px;
}

.section-head p {
  margin-top: 6px;
  color: #909399;
  font-size: 13px;
}

.section-more {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #409eff;
  white-space: nowrap;
}

.section--soft {
  background: #f8fafc;
}

.category-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.category-card {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  padding: 16px;
  color: #303133;
  transition: border-color 0.18s ease, transform 0.18s ease;
}

.category-card:hover {
  border-color: #c6e2ff;
  transform: translateY(-2px);
  color: #303133;
}

.category-card__icon {
  width: 36px;
  height: 36px;
  display: grid;
  place-items: center;
  border-radius: 9px;
  background: #ecf5ff;
  color: #409eff;
  margin-bottom: 12px;
}

.category-card strong {
  display: block;
  font-size: 14px;
}

.category-card small {
  display: block;
  margin-top: 3px;
  color: #909399;
  font-size: 12px;
}

.project-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.region-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.region-chip {
  border: 1px solid #dcdfe6;
  background: #fff;
  color: #606266;
  padding: 9px 14px;
  border-radius: 999px;
  cursor: pointer;
  font-size: 13px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.region-chip:hover {
  border-color: #409eff;
  color: #409eff;
}

.region-chip span {
  min-width: 22px;
  padding: 1px 6px;
  border-radius: 999px;
  background: #f2f3f5;
  color: #909399;
  font-size: 11px;
}

.ai-band {
  background: linear-gradient(120deg, #1f5fa8, #2f7fd1 60%, #409eff);
  color: #fff;
  padding: 38px 0;
}

.ai-band__inner {
  display: flex;
  align-items: center;
  gap: 20px;
}

.ai-band__icon {
  width: 58px;
  height: 58px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.14);
  border: 1px solid rgba(255, 255, 255, 0.2);
  display: grid;
  place-items: center;
  flex-shrink: 0;
}

.ai-band__copy {
  flex: 1;
}

.ai-band h2 {
  font-size: 24px;
}

.ai-band p {
  margin-top: 6px;
  color: rgba(255, 255, 255, 0.75);
  font-size: 13px;
}

.ai-band :deep(.el-button--primary) {
  background: #fff;
  border-color: #fff;
  color: #2c77c9;
}

.capability-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.capability-grid :deep(.el-card__body) {
  padding: 24px;
}

.capability-grid :deep(.el-icon) {
  color: #409eff;
}

.capability-grid h3 {
  margin-top: 14px;
  font-size: 17px;
}

.capability-grid p {
  margin-top: 6px;
  color: #606266;
  font-size: 13px;
  line-height: 1.75;
}

@media (max-width: 1080px) {
  .hero__inner {
    grid-template-columns: 1fr;
    gap: 34px;
  }

  .category-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

@media (max-width: 860px) {
  .project-grid,
  .capability-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .category-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 620px) {
  .hero {
    padding: 36px 0 24px;
  }

  .hero h1 {
    font-size: 36px;
  }

  .hero-stats {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }

  .metric-band__inner {
    grid-template-columns: repeat(2, 1fr);
  }

  .metric:nth-child(2) {
    border-right: 0;
  }

  .project-grid,
  .capability-grid,
  .category-grid {
    grid-template-columns: 1fr;
  }

  .ai-band__inner {
    flex-direction: column;
    align-items: flex-start;
  }

  .section-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }
}
</style>