import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'node:path'
import fs from 'node:fs'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

function staticMiddleware(prefix, rootDir) {
  return (req, res, next) => {
    const urlPath = decodeURIComponent((req.url || '').split('?')[0])
    const filePath = path.normalize(path.join(rootDir, urlPath))
    if (!filePath.startsWith(path.normalize(rootDir))) return next()
    if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) return next()
    const ext = path.extname(filePath).toLowerCase()
    const types = {
      '.json': 'application/json; charset=utf-8',
      '.jpg': 'image/jpeg',
      '.jpeg': 'image/jpeg',
      '.png': 'image/png',
      '.webp': 'image/webp'
    }
    res.setHeader('Content-Type', types[ext] || 'application/octet-stream')
    res.setHeader('Cache-Control', 'no-store')
    fs.createReadStream(filePath).pipe(res)
  }
}

/**
 * 开发期专用：
 * /mock/*.json   -> frontend/mock 下的真实离线数据
 * /mock-media/*  -> 项目根目录 media/ 下的 161 张 curated 图片
 * 生产构建不会包含这两个目录。
 */
function mockDataPlugin() {
  return {
    name: 'feiyi-mock-data',
    configureServer(server) {
      server.middlewares.use('/mock-media', staticMiddleware('/mock-media', path.resolve(__dirname, '../media')))
      server.middlewares.use('/mock', staticMiddleware('/mock', path.resolve(__dirname, 'mock')))
    }
  }
}

/**
 * 生产构建把 virtual:feiyi-mock 指向空模块，避免把 mock 代码和测试账号打进 dist。
 * 开发环境仍指向 src/mock/index.js。
 */
function mockModulePlugin() {
  let isBuild = false
  return {
    name: 'feiyi-mock-module',
    configResolved(config) {
      isBuild = config.command === 'build'
    },
    resolveId(id) {
      if (id === 'virtual:feiyi-mock') return '\0virtual:feiyi-mock'
      return null
    },
    load(id) {
      if (id !== '\0virtual:feiyi-mock') return null
      const target = isBuild ? 'src/mock/empty.js' : 'src/mock/index.js'
      return `export * from ${JSON.stringify(path.resolve(__dirname, target).replace(/\\/g, '/'))}`
    }
  }
}

export default defineConfig({
  plugins: [vue(), mockDataPlugin(), mockModulePlugin()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src')
    }
  },
  server: {
    port: 5173,
    host: '0.0.0.0',
    proxy: {
      // 真实后端就绪后，把 VITE_USE_MOCK 改为 false，
      // /api 会代理到 Flask，避免开发期跨域 Cookie/CSRF 问题。
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true
      },
      // 后端如果通过 /media/... 提供图片，开发期也代理过去
      '/media': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: 'dist',
    sourcemap: false
  }
})