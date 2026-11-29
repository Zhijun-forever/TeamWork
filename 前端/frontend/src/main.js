import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'
import './styles/base.css'
import App from './App.vue'
import router from './router'
import { API_BASE_URL, USE_MOCK } from '@/api/http'

// 浏览器控制台可直接输入 FEIYI_ENV 查看当前环境
window.FEIYI_ENV = Object.freeze({
  mode: import.meta.env.MODE,
  dev: import.meta.env.DEV,
  prod: import.meta.env.PROD,
  mock: USE_MOCK,
  dataSource: USE_MOCK ? 'mock' : 'live',
  apiBaseURL: API_BASE_URL
})

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(ElementPlus, { locale: zhCn })
app.mount('#app')