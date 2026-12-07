<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import CoverImage from './CoverImage.vue'
import StatusTag from './StatusTag.vue'
import AppIcon from './AppIcon.vue'
import { formatNumber, truncate } from '@/utils/format'

const props = defineProps({
  project: { type: Object, required: true },
  showStatus: { type: Boolean, default: false }
})

const router = useRouter()
const detailPath = computed(() => `/projects/${props.project.id}`)

function open() {
  router.push(detailPath.value)
}
</script>

<template>
  <article class="project-card" tabindex="0" @click="open" @keydown.enter="open">
    <div class="project-card__cover">
      <CoverImage :src="project.cover" :title="project.title" :alt="project.title" ratio="16 / 10" />
      <span class="project-card__category">{{ project.category }}</span>
    </div>
    <div class="project-card__body">
      <div class="project-card__meta">
        <StatusTag v-if="showStatus" :status="project.status" />
        <el-tag v-else type="success" effect="light" round>已收录</el-tag>
        <el-tag type="info" effect="plain" round>{{ project.level }}</el-tag>
      </div>
      <h3 class="project-card__title">{{ project.title }}</h3>
      <p class="project-card__summary">{{ truncate(project.summary, 78) }}</p>
      <div class="project-card__foot">
        <span><AppIcon name="map" :size="14" /> {{ project.region }}</span>
        <span><AppIcon name="view" :size="14" /> {{ formatNumber(project.views) }}</span>
      </div>
    </div>
  </article>
</template>

<style scoped>
.project-card {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
  display: flex;
  flex-direction: column;
  outline: none;
}

.project-card:hover,
.project-card:focus-visible {
  transform: translateY(-3px);
  border-color: #c6e2ff;
  box-shadow: 0 10px 28px rgba(64, 158, 255, 0.12);
}

.project-card__cover {
  position: relative;
}

.project-card__category {
  position: absolute;
  left: 12px;
  top: 12px;
  padding: 3px 9px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.52);
  color: #fff;
  font-size: 12px;
  backdrop-filter: blur(4px);
}

.project-card__body {
  padding: 14px 16px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

.project-card__meta {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.project-card__title {
  font-size: 17px;
  font-weight: 650;
  color: #303133;
  line-height: 1.4;
}

.project-card__summary {
  color: #606266;
  font-size: 13px;
  line-height: 1.65;
  flex: 1;
}

.project-card__foot {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-top: 10px;
  border-top: 1px solid #f2f3f5;
  color: #909399;
  font-size: 12px;
}

.project-card__foot span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
}

.project-card__foot span:first-child {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>