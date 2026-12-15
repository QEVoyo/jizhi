import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
      'three/addons': 'three/examples/jsm'
    },
  },
  server: {
    // 局域网联调：手机/另一台电脑通过 http://<本机IP>:5173 访问。
    // 默认只绑 localhost 时，换设备/换网络会连不上。生产构建不受影响。
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      // 注意：必须是 '/api/' 而不是 '/api'——后者会把 /api-center 等前端路由也代理到后端（刷新即 404）
      '/api/': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api\//, '/'),
      },
    },
  },
})