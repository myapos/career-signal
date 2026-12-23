import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'

const sourceUrl = new URL('./src', import.meta.url)
const sourcePath = decodeURIComponent(sourceUrl.pathname).replace(/^\/(?=[A-Za-z]:\/)/, '')
const sourceRoot = sourceUrl.host ? `//${sourceUrl.host}${sourcePath}` : sourcePath

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '')

  return {
    plugins: [vue()],
    resolve: { alias: { '@': sourceRoot } },
    server: {
      proxy: { '/api': env.CAREERSIGNAL_API_ORIGIN ?? 'http://127.0.0.1:8000' },
    },
  }
})
