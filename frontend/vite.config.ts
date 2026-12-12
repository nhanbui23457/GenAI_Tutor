
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'
import { loadEnv } from 'vite'

// Test nằm ngoài frontend, ở <repo>/tests/frontend/unit.
const unitTests = fileURLToPath(new URL('../tests/frontend/unit/', import.meta.url))

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  const proxy = {
    '/api': {
      target: env.API_PROXY_TARGET || 'http://127.0.0.1:8000',
      changeOrigin: true,
    },
  }

  return {
    plugins: [react()],
    // Test ở ngoài thư mục frontend vẫn phải dùng thư viện trong frontend/node_modules
    // (gốc repo có node_modules riêng với bản react khác → lỗi hai bản React).
    resolve: { dedupe: ['react', 'react-dom', 'react-router-dom', '@testing-library/react', '@testing-library/jest-dom', 'vitest'] },
    // Chỉ khi chạy Vitest mới cho Vite đọc thêm thư mục test ngoài frontend; dev server giữ mặc định.
    server: { proxy, ...(mode === 'test' ? { fs: { allow: [fileURLToPath(new URL('./', import.meta.url)), unitTests] } } : {}) },
    preview: { proxy },
    test: {
      dir: unitTests,
      include: ['**/*.test.{ts,tsx}'],
      environment: 'jsdom',
      setupFiles: [`${unitTests}setup.ts`],
    },
  }
})
