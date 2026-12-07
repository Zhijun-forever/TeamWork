<script setup>
import { computed } from 'vue'

const props = defineProps({
  src: { type: String, default: '' },
  alt: { type: String, default: '' },
  title: { type: String, default: '' },
  ratio: { type: String, default: '4 / 3' }
})

const initial = computed(() => String(props.title || '非').trim().slice(0, 1))
</script>

<template>
  <div class="cover-image" :style="{ aspectRatio: ratio }">
    <el-image v-if="src" :src="src" :alt="alt || title" fit="cover" loading="lazy" class="cover-image__img">
      <template #error>
        <div class="cover-image__fallback">
          <span>{{ initial }}</span>
        </div>
      </template>
    </el-image>
    <div v-else class="cover-image__fallback">
      <span>{{ initial }}</span>
    </div>
  </div>
</template>

<style scoped>
.cover-image {
  position: relative;
  overflow: hidden;
  width: 100%;
  background: linear-gradient(135deg, #dbeafe, #bfdbfe);
}

.cover-image__img,
.cover-image :deep(.el-image__inner) {
  width: 100%;
  height: 100%;
}

.cover-image__fallback {
  width: 100%;
  height: 100%;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #e8f3ff, #cfe4ff 55%, #eaf1ff);
  color: #337ecc;
  font-size: 44px;
  font-weight: 700;
  letter-spacing: 2px;
  user-select: none;
}
</style>