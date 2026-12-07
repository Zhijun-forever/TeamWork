<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AppIcon from '@/components/AppIcon.vue'
import CoverImage from '@/components/CoverImage.vue'
import ProjectCard from '@/components/ProjectCard.vue'
import EmptyState from '@/components/EmptyState.vue'
import ProjectLocation from '@/components/ProjectLocation.vue'
import ProjectComments from '@/components/ProjectComments.vue'
import { projectsApi } from '@/api'
import { formatDate, formatNumber } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const detail = ref(null)
const related = ref([])
const activeTab = ref('overview')

const project = computed(() => detail.value?.project || null)
const projectDetail = computed(() => detail.value?.detail || {})
const media = computed(() => detail.value?.media || [])
const tags = computed(() => detail.value?.tags || [])
const permissions = computed(() => detail.value?.permissions || {})
const location = computed(() => detail.value?.location || null)
const mediaUrls = computed(() => media.value.map((item) => item.url).filter(Boolean))

async function load() {
  loading.value = true
  error.value = ''
  detail.value = null
  related.value = []
  try {
    const data = await projectsApi.get(route.params.id)
    detail.value = data
    if (data.project) {
      const result = await projectsApi.list({
        category: data.project.category,
        page: 1,
        per_page: 5
      })
      related.value = (result.items || []).filter((item) => item.id !== data.project.id).slice(0, 4)
    }
  } catch (err) {
    error.value = err.message || '项目加载失败'
  } finally {
    loading.value = false
  }
}

watch(() => route.params.id, load, { immediate: true })

function goBack() {
  router.push('/projects')
}
</script>

<template>
  <div class="detail-page">
    <div class="container">
      <el-breadcrumb separator="/" class="detail-crumb">
        <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: '/projects' }">项目库</el-breadcrumb-item>
        <el-breadcrumb-item>{{ project?.category || '项目详情' }}</el-breadcrumb-item>
        <el-breadcrumb-item>{{ project?.title || '加载中' }}</el-breadcrumb-item>
      </el-breadcrumb>

      <el-skeleton v-if="loading" :rows="10" animated />

      <EmptyState v-else-if="error" :description="error">
        <el-button type="primary" @click="goBack">返回项目库</el-button>
      </EmptyState>

      <template v-else-if="project">
        <div class="detail-hero">
          <div class="detail-hero__cover">
            <CoverImage :src="project.cover" :title="project.title" :alt="project.title" ratio="16 / 10" />
            <div class="detail-hero__label">
              {{ [project.category, project.batch, project.region].filter(Boolean).join(' · ') }}
            </div>
          </div>
          <div class="detail-hero__body">
            <div class="detail-tags">
              <el-tag type="success" effect="light" round>已收录</el-tag>
              <el-tag type="info" effect="plain" round>{{ project.level }}</el-tag>
              <el-tag v-for="tag in tags" :key="tag" type="info" effect="plain" round>{{ tag }}</el-tag>
            </div>
            <h1>{{ project.title }}</h1>
            <p class="detail-summary">{{ project.summary }}</p>
            <div class="detail-meta">
              <span><AppIcon name="map" :size="15" /> {{ project.region }}</span>
              <span><AppIcon name="calendar" :size="15" /> {{ project.batch || '国家级名录' }}</span>
              <span><AppIcon name="view" :size="15" /> {{ formatNumber(project.views) }} 次浏览</span>
              <span><AppIcon name="picture" :size="15" /> {{ media.length }} 张影像</span>
            </div>
            <div class="detail-actions">
              <el-button v-if="permissions.can_edit" type="primary" @click="router.push(`/admin/projects/${project.id}/edit`)">
                <AppIcon name="edit" :size="16" /> 编辑项目
              </el-button>
              <a v-if="project.source_url" :href="project.source_url" target="_blank" rel="noopener">
                <el-button>
                  <AppIcon name="link" :size="16" /> 官方来源
                </el-button>
              </a>
            </div>
          </div>
        </div>

        <!-- 项目位置：仅当管理员填写了位置（地址或坐标）时才出现 -->
        <ProjectLocation v-if="location" :location="location" :title="project.title" />

        <div class="detail-layout">
          <div class="detail-main">
            <el-card shadow="never">
              <el-tabs v-model="activeTab">
                <el-tab-pane label="项目概览" name="overview">
                  <div class="prose">
                    <p v-for="(paragraph, index) in String(projectDetail.content || '').split(/\n+/).filter(Boolean)" :key="index">
                      {{ paragraph }}
                    </p>
                    <p v-if="!projectDetail.content" class="text-muted">暂无详细内容。</p>
                  </div>
                </el-tab-pane>
                <el-tab-pane label="历史渊源" name="history">
                  <div class="prose">
                    <p v-for="(paragraph, index) in String(projectDetail.history || '').split(/\n+/).filter(Boolean)" :key="index">
                      {{ paragraph }}
                    </p>
                  </div>
                </el-tab-pane>
                <el-tab-pane label="保护与传承" name="protection">
                  <div class="prose">
                    <p v-for="(paragraph, index) in String(projectDetail.protection || '').split(/\n+/).filter(Boolean)" :key="index">
                      {{ paragraph }}
                    </p>
                    <p>{{ projectDetail.inheritance }}</p>
                  </div>
                </el-tab-pane>
                <el-tab-pane :label="`影像资料（${media.length}）`" name="media">
                  <div v-if="media.length" class="media-grid">
                    <figure v-for="item in media" :key="item.id" class="media-item">
                      <el-image
                        :src="item.url"
                        :alt="item.caption || project.title"
                        fit="cover"
                        loading="lazy"
                        :preview-src-list="mediaUrls"
                        preview-teleported
                      />
                      <figcaption v-if="item.caption">{{ item.caption }}</figcaption>
                    </figure>
                  </div>
                  <EmptyState v-else description="暂无可用影像" />
                </el-tab-pane>
              </el-tabs>
            </el-card>

            <el-card class="source-card" shadow="never">
              <div class="source-card__title"><AppIcon name="link" :size="17" /> 资料来源</div>
              <p class="muted-note">
                资料来自公开名录与项目保护单位公开材料；图片版权归原作者及原网站所有，
                引用请保留来源页面、作者署名与许可链接。
              </p>
              <a v-if="project.source_url" :href="project.source_url" target="_blank" rel="noopener">
                {{ project.source_url }}
              </a>
            </el-card>
          </div>

          <aside class="detail-side">
            <el-card shadow="never">
              <div class="side-title">项目信息</div>
              <dl class="side-meta">
                <div><dt>项目 ID</dt><dd>{{ project.id }}</dd></div>
                <div><dt>所属门类</dt><dd>{{ project.category }}</dd></div>
                <div><dt>名录级别</dt><dd>{{ project.level }}</dd></div>
                <div><dt>所在地区</dt><dd>{{ project.region }}</dd></div>
                <div><dt>保护单位</dt><dd>{{ project.protection_unit || '未标注' }}</dd></div>
                <div><dt>公布批次</dt><dd>{{ project.batch || '—' }}</dd></div>
                <div><dt>最近更新</dt><dd>{{ formatDate(project.updated_at) }}</dd></div>
              </dl>
            </el-card>

            <el-card shadow="never">
              <div class="side-title">资料来源</div>
              <div class="source-timeline">
                <div class="source-item">
                  <span class="source-item__dot"></span>
                  <div>
                    <strong>纳入平台项目库</strong>
                    <small>{{ formatDate(project.created_at) }}</small>
                  </div>
                </div>
                <div class="source-item">
                  <span class="source-item__dot source-item__dot--success"></span>
                  <div>
                    <strong>公开名录核对</strong>
                    <small>地区、门类与批次以官方名录为准</small>
                  </div>
                </div>
              </div>
            </el-card>
          </aside>
        </div>

        <!-- 项目留言：登录用户可发表，游客只读；默认展示前三条 -->
        <ProjectComments :project-id="project.id" />

        <section v-if="related.length" class="related-section">
          <div class="section-head">
            <div>
              <h2>相关项目</h2>
              <p>同门类或同地区的其他公开项目。</p>
            </div>
          </div>
          <div class="related-grid">
            <ProjectCard v-for="item in related" :key="item.id" :project="item" />
          </div>
        </section>
      </template>
    </div>
  </div>
</template>

<style scoped>
.detail-page {
  padding: 24px 0 48px;
}

.detail-crumb {
  margin-bottom: 18px;
}

.detail-hero {
  display: grid;
  grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.1fr);
  gap: 32px;
  align-items: center;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 14px;
  padding: 20px;
}

.detail-hero__cover {
  position: relative;
  border-radius: 10px;
  overflow: hidden;
}

.detail-hero__label {
  position: absolute;
  left: 12px;
  bottom: 12px;
  right: 12px;
  padding: 8px 12px;
  border-radius: 8px;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  font-size: 12px;
  backdrop-filter: blur(4px);
}

.detail-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.detail-hero h1 {
  margin-top: 14px;
  font-size: clamp(28px, 3vw, 38px);
  letter-spacing: -0.8px;
  line-height: 1.3;
}

.detail-summary {
  margin-top: 12px;
  color: #606266;
  font-size: 14px;
  line-height: 1.9;
}

.detail-meta {
  margin-top: 18px;
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  color: #909399;
  font-size: 13px;
}

.detail-meta span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.detail-actions {
  margin-top: 22px;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.detail-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 20px;
  margin-top: 20px;
  align-items: start;
}

.detail-main {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.prose {
  color: #303133;
  font-size: 15px;
  line-height: 1.95;
  padding: 6px 2px 12px;
}

.prose p + p {
  margin-top: 12px;
}

.media-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  padding: 6px 2px 12px;
}

.media-item {
  margin: 0;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  overflow: hidden;
  background: #fff;
}

.media-item :deep(.el-image) {
  width: 100%;
  aspect-ratio: 4 / 3;
}

.media-item figcaption,
.media-item small {
  display: block;
  padding: 7px 9px;
  color: #606266;
  font-size: 12px;
  line-height: 1.5;
}

.media-item small {
  color: #a8abb2;
  padding-top: 0;
}

.source-card__title,
.side-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 10px;
}

.source-card a {
  display: block;
  margin-top: 10px;
  font-size: 12px;
  word-break: break-all;
}

.detail-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.side-meta {
  margin: 0;
  display: grid;
  gap: 10px;
}

.side-meta div {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
}

.side-meta dt {
  color: #909399;
  flex-shrink: 0;
}

.side-meta dd {
  margin: 0;
  color: #303133;
  text-align: right;
  word-break: break-word;
}

.source-timeline {
  display: grid;
  gap: 14px;
}

.source-item {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.source-item__dot {
  width: 8px;
  height: 8px;
  margin-top: 6px;
  border-radius: 50%;
  background: #409eff;
  flex-shrink: 0;
}

.source-item__dot--success {
  background: #67c23a;
}

.source-item strong {
  display: block;
  font-size: 13px;
}

.source-item small {
  display: block;
  margin-top: 2px;
  color: #909399;
  font-size: 11px;
  line-height: 1.5;
}

.related-section {
  margin-top: 36px;
}

.section-head h2 {
  font-size: 22px;
}

.section-head p {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}

.related-grid {
  margin-top: 18px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

@media (max-width: 1080px) {
  .detail-hero {
    grid-template-columns: 1fr;
  }

  .detail-layout {
    grid-template-columns: 1fr;
  }

  .related-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 620px) {
  .detail-hero {
    padding: 14px;
  }

  .media-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .related-grid {
    grid-template-columns: 1fr;
  }
}
</style>