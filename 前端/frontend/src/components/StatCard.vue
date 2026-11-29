<script setup>
import AppIcon from './AppIcon.vue'

defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], default: 0 },
  suffix: { type: String, default: '' },
  icon: { type: String, default: 'chart' },
  tone: { type: String, default: 'primary' }
})
</script>

<template>
  <el-card class="stat-card" shadow="never">
    <div class="stat-card__icon" :class="`stat-card__icon--${tone}`">
      <AppIcon :name="icon" :size="22" />
    </div>
    <div class="stat-card__body">
      <div class="stat-card__label">{{ label }}</div>
      <div class="stat-card__value">
        {{ value }}<small v-if="suffix">{{ suffix }}</small>
      </div>
    </div>
  </el-card>
</template>


<style scoped>
.stat-card {
  height: 100%;
}

.stat-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
}

.stat-card__icon {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}

.stat-card__icon--primary {
  background: #ecf5ff;
  color: #409eff;
}

.stat-card__icon--success {
  background: #f0f9eb;
  color: #67c23a;
}

.stat-card__icon--warning {
  background: #fdf6ec;
  color: #e6a23c;
}

.stat-card__icon--danger {
  background: #fef0f0;
  color: #f56c6c;
}

.stat-card__label {
  color: #909399;
  font-size: 13px;
}

.stat-card__value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1.3;
  color: #303133;
}

.stat-card__value small {
  margin-left: 4px;
  font-size: 13px;
  font-weight: 400;
  color: #909399;
}
</style>