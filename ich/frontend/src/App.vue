<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

function handleUnauthorized() {
  auth.clear()
  if (route.meta.requiresAuth) {
    router.replace({ name: 'login', query: { redirect: route.fullPath } })
  }
}

onMounted(() => {
  window.addEventListener('feiyi:unauthorized', handleUnauthorized)
  auth.fetchMe()
})

onBeforeUnmount(() => {
  window.removeEventListener('feiyi:unauthorized', handleUnauthorized)
})
</script>

<template>
  <router-view />
</template>