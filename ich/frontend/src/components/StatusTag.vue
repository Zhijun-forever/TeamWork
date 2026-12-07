<script setup>
import { computed } from 'vue'
import { STATUS_LABELS, STATUS_TYPES } from '@/utils/constants'

const props = defineProps({
  status: { type: String, default: 'draft' }
})

const label = computed(() => STATUS_LABELS[props.status] || props.status)
const type = computed(() => STATUS_TYPES[props.status] || 'info')
</script>

<template>
  <el-tag :type="type" effect="light" round>{{ label }}</el-tag>
</template>