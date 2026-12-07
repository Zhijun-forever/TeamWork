<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AdminAside from '@/components/AdminAside.vue'
import AdminTopbar from '@/components/AdminTopbar.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()

const collapsed = ref(false)
const drawerOpen = ref(false)
const isMobile = ref(false)

function syncViewport() {
  isMobile.value = window.innerWidth <= 900
  if (!isMobile.value) drawerOpen.value = false
}

function toggleAside() {
  if (isMobile.value) drawerOpen.value = !drawerOpen.value
  else collapsed.value = !collapsed.value
}

onMounted(async () => {
  syncViewport()
  window.addEventListener('resize', syncViewport)
  await auth.fetchMe()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', syncViewport)
})

watch(
  () => route.fullPath,
  () => {
    drawerOpen.value = false
  }
)
</script>

<template>
  <div class="admin-shell">
    <AdminAside v-if="!isMobile" class="admin-shell__aside" :collapsed="collapsed" />

    <div class="admin-shell__body">
      <AdminTopbar :title="route.meta.title" @toggle-aside="toggleAside" />
      <main class="admin-content">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>

    <el-drawer v-model="drawerOpen" direction="ltr" size="240px" :with-header="false">
      <AdminAside :collapsed="false" @navigate="drawerOpen = false" />
    </el-drawer>
  </div>
</template>

<style scoped>
.admin-shell {
  min-height: 100vh;
  display: flex;
  background: #f5f7fa;
}

.admin-shell__aside {
  position: sticky;
  top: 0;
  height: 100vh;
}

.admin-shell__body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.admin-content {
  flex: 1;
  width: 100%;
  max-width: 1500px;
  margin: 0 auto;
  padding: 24px;
}

@media (max-width: 900px) {
  .admin-content {
    padding: 16px;
  }
}
</style>

<style>
.admin-shell .el-drawer__body {
  padding: 0;
}
</style>