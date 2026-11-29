<script setup>
defineProps({
  total: { type: Number, default: 0 },
  page: { type: Number, default: 1 },
  perPage: { type: Number, default: 12 }
})

const emit = defineEmits(['update:page'])
</script>

<template>
  <div v-if="total > perPage" class="pagination-bar">
    <span class="pagination-bar__total">共 {{ total }} 条</span>
    <el-pagination
      background
      layout="prev, pager, next, jumper"
      :total="total"
      :page-size="perPage"
      :current-page="page"
      @current-change="emit('update:page', $event)"
    />
  </div>
</template>

<style scoped>
.pagination-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-top: 20px;
  flex-wrap: wrap;
}

.pagination-bar__total {
  color: #909399;
  font-size: 13px;
}

@media (max-width: 520px) {
  .pagination-bar {
    justify-content: center;
  }

  .pagination-bar__total {
    display: none;
  }
}
</style>