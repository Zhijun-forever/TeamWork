// 生产构建专用空模块：确保 mock 代码不会进入 dist。
export async function mockRequest() {
  throw new Error('mock 已禁用：生产环境请设置 VITE_USE_MOCK=false 并连接后端 /api')
}