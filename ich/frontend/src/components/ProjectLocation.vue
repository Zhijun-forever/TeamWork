<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { configApi } from '@/api'
import { loadTencentMap, renderMarkerMap, tencentMapLink } from '@/utils/tencentMap'

const props = defineProps({
  location: { type: Object, required: true },
  title: { type: String, default: '' }
})

const mapEl = ref(null)
const mapError = ref('')
const mapReady = ref(false)
let mapInstance = null

const hasCoords = computed(
  () =>
    props.location?.has_coords ||
    (props.location?.lng !== null && props.location?.lng !== undefined && props.location?.lat !== null && props.location?.lat !== undefined)
)
const isDefault = computed(() => Boolean(props.location?.is_default))
const externalLink = computed(() => (hasCoords.value ? tencentMapLink({ ...props.location, title: props.title }) : ''))
const coordText = computed(() =>
  hasCoords.value ? `${Number(props.location.lng).toFixed(4)}, ${Number(props.location.lat).toFixed(4)}` : ''
)

async function ensureMap() {
  if (!hasCoords.value || !mapEl.value) return
  try {
    const config = await configApi.get()
    const key = config?.map?.key
    if (!config?.map?.enabled || !key) {
      mapError.value = '未配置腾讯地图 key'
      return
    }
    const TMap = await loadTencentMap(key)
    const instance = renderMarkerMap(mapEl.value, TMap, props.location, { title: props.title })
    mapInstance = instance.map
    mapReady.value = true
  } catch (error) {
    mapError.value = error.message || '地图加载失败'
  }
}

onMounted(ensureMap)

onBeforeUnmount(() => {
  if (mapInstance && typeof mapInstance.destroy === 'function') mapInstance.destroy()
  mapInstance = null
})
</script>

<template>
  <section class="location-section">
    <div class="location-head">
      <h2><AppIcon name="map" :size="18" /> 项目位置</h2>
      <p>
        <template v-if="isDefault">
          该项目尚未标注发祥地，地图默认定位到北京天安门广场，仅供演示参考。
        </template>
        <template v-else>标注为项目发祥地或保护单位所在地，仅供参观与调研参考。</template>
      </p>
    </div>

    <el-card shadow="never" class="location-card">
      <div class="location-body">
        <div class="location-info">
          <div class="location-address">
            <AppIcon name="location" :size="16" />
            <span>{{ location.address || '北京天安门广场' }}</span>
          </div>
          <el-tag v-if="isDefault" size="small" type="info" effect="plain" class="location-badge">
            默认位置（该项目未标注发祥地）
          </el-tag>
          <div v-if="coordText" class="location-coord">
            {{ isDefault ? '默认坐标' : '经纬度' }}：{{ coordText }}
          </div>
          <a v-if="externalLink" :href="externalLink" target="_blank" rel="noopener" class="location-link">
            在腾讯地图中打开 <AppIcon name="link" :size="14" />
          </a>
        </div>

        <div v-if="hasCoords" class="location-map-wrap">
          <div ref="mapEl" class="location-map" :class="{ 'is-ready': mapReady }"></div>
          <div v-if="mapError && !mapReady" class="location-map__fallback">
            <AppIcon name="map" :size="26" />
            <p>{{ mapError }}</p>
            <a v-if="externalLink" :href="externalLink" target="_blank" rel="noopener">点击在地图网站查看</a>
          </div>
        </div>
      </div>
    </el-card>
  </section>
</template>

<style scoped>
.location-section {
  margin-top: 24px;
}

.location-head {
  display: flex;
  align-items: baseline;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.location-head h2 {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 20px;
}

.location-head p {
  color: #909399;
  font-size: 13px;
}

.location-body {
  display: grid;
  grid-template-columns: minmax(0, 320px) minmax(0, 1fr);
  gap: 20px;
  align-items: stretch;
}

.location-info {
  display: flex;
  flex-direction: column;
  gap: 10px;
  justify-content: center;
}

.location-address {
  display: flex;
  gap: 6px;
  align-items: flex-start;
  font-size: 15px;
  color: #303133;
  line-height: 1.7;
}

.location-coord {
  font-size: 12px;
  color: #909399;
  font-variant-numeric: tabular-nums;
}

.location-badge {
  align-self: flex-start;
}

.location-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #409eff;
}

.location-map-wrap {
  position: relative;
  min-height: 260px;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid #ebeef5;
  background: #f5f7fa;
}

.location-map {
  width: 100%;
  height: 260px;
  opacity: 0;
  transition: opacity 0.25s ease;
}

.location-map.is-ready {
  opacity: 1;
}

.location-map__fallback {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #909399;
  font-size: 13px;
  text-align: center;
  padding: 16px;
}

.location-map__fallback a {
  color: #409eff;
  font-size: 13px;
}

@media (max-width: 860px) {
  .location-body {
    grid-template-columns: 1fr;
  }
}
</style>