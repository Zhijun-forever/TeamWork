/**
 * 腾讯地图 JS API GL 动态加载与常用封装。
 *
 * key 由后端 /api/config 下发（前端 key 本就是浏览器可见凭据），
 * 不在源码里硬编码；加载失败时调用方回退为纯文字地址 + 外链。
 */

const SDK_URL = 'https://map.qq.com/api/gljs?v=1.exp'

let pending = null

export function loadTencentMap(key) {
  if (typeof window === 'undefined') return Promise.reject(new Error('当前环境不支持地图'))
  if (window.TMap) return Promise.resolve(window.TMap)
  if (!key) return Promise.reject(new Error('未配置地图 key'))
  if (pending) return pending

  pending = new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = `${SDK_URL}&key=${encodeURIComponent(key)}`
    script.async = true
    script.onload = () => {
      if (window.TMap) resolve(window.TMap)
      else reject(new Error('地图 SDK 初始化失败'))
    }
    script.onerror = () => {
      pending = null
      reject(new Error('地图 SDK 加载失败（请检查 key 白名单或网络）'))
    }
    document.head.appendChild(script)
  })
  return pending
}

/** 在容器内渲染带标注点的地图，返回 { map, marker }（供组件卸载时清理） */
export function renderMarkerMap(container, TMap, { lng, lat }, { zoom = 12, title = '' } = {}) {
  const center = new TMap.LatLng(Number(lat), Number(lng))
  const map = new TMap.Map(container, { center, zoom, viewMode: '2D' })
  const marker = new TMap.MultiMarker({
    map,
    styles: { marker: new TMap.MarkerStyle({ width: 26, height: 34, anchor: { x: 13, y: 34 } }) },
    geometries: [{ id: 'project', styleId: 'marker', position: center, properties: { title } }]
  })
  return { map, marker }
}

/** 腾讯地图网页版标注链接（无 SDK 时的降级入口） */
export function tencentMapLink({ lng, lat, title = '' }) {
  const name = encodeURIComponent(title || '项目位置')
  return `https://map.qq.com/?type=marker&pointx=${lng}&pointy=${lat}&name=${name}&zoom=13`
}