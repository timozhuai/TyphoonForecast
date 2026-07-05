import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'


// https://vite.dev/config/
export default defineConfig({
  // vue()插件让Vite能够处理.vue文件
  plugins: [vue()],
  server: {
    proxy: {
      // 设置后端代理方便接口请求
      '/flask': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/flask/, '')//^匹配flask字符
      },

    }
  }
})
