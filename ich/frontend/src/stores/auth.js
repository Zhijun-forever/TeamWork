import { defineStore } from 'pinia'
import { authApi, meApi } from '@/api'
import { ROLE_HOME, ROLE_LABELS } from '@/utils/constants'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    initialized: false,
    loadingPromise: null
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.user),
    role: (state) => state.user?.role || '',
    roleLabel: (state) => ROLE_LABELS[state.user?.role] || '',
    displayName: (state) => state.user?.real_name || state.user?.username || '',
    homePath: (state) => ROLE_HOME[state.user?.role] || '/'
  },
  actions: {
    async fetchMe(force = false) {
      if (this.initialized && !force) return this.user
      if (this.loadingPromise) return this.loadingPromise
      this.loadingPromise = meApi
        .get()
        .then((data) => {
          this.user = data?.user || data || null
          return this.user
        })
        .catch(() => {
          this.user = null
          return null
        })
        .finally(() => {
          this.initialized = true
          this.loadingPromise = null
        })
      return this.loadingPromise
    },
    async login(payload) {
      const data = await authApi.login(payload)
      this.user = data?.user || null
      this.initialized = true
      return data
    },
    async logout() {
      try {
        await authApi.logout()
      } finally {
        this.clear()
      }
    },
    clear() {
      this.user = null
      this.initialized = true
    },
    hasAnyRole(roles) {
      if (!roles || !roles.length) return true
      return roles.includes(this.role)
    }
  }
})