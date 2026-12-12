// Chạy toàn bộ E2E (API giả lập): tự bật Vite trên cổng tạm, chạy từng file, tắt Vite.
// Proxy /api trỏ tới cổng đóng (127.0.0.1:9) để nếu có request lọt khỏi mock thì cũng không tới backend/Supabase.
//   npm run test:e2e                 # tất cả
//   npm run test:e2e -- auth guard   # chỉ vài file
import { spawn, spawnSync } from 'node:child_process'
import { createServer } from 'node:net'
import { fileURLToPath } from 'node:url'

const frontend = fileURLToPath(new URL('../../../frontend/', import.meta.url))
const ALL = ['auth', 'guard', 'learning', 'ai-tutor', 'student-study', 'student-me', 'admin', 'admin-content', 'admin-questions']
const selected = process.argv.slice(2).length ? process.argv.slice(2) : ALL

const port = await new Promise((resolve) => {
  const server = createServer().listen(0, '127.0.0.1', () => { const { port } = server.address(); server.close(() => resolve(port)) })
})
const origin = `http://127.0.0.1:${port}`
const vite = spawn(process.execPath, [fileURLToPath(new URL('../../../frontend/node_modules/vite/bin/vite.js', import.meta.url)), '--host', '127.0.0.1', '--port', String(port), '--strictPort'], {
  cwd: frontend, env: { ...process.env, API_PROXY_TARGET: 'http://127.0.0.1:9', VITE_API_URL: '/api/v1' }, stdio: 'ignore',
})

async function waitReady() {
  for (let i = 0; i < 60; i += 1) {
    try { if ((await fetch(origin)).ok) return } catch { /* chưa lên */ }
    await new Promise((resolve) => setTimeout(resolve, 500))
  }
  throw new Error('Vite không khởi động được')
}

let failed = 0
try {
  await waitReady()
  console.log(`Vite: ${origin}\n`)
  for (const name of selected) {
    console.log(`=== ${name} ===`)
    const result = spawnSync(process.execPath, [fileURLToPath(new URL(`./${name}.mjs`, import.meta.url))], {
      cwd: frontend, env: { ...process.env, E2E_FRONTEND_URL: origin }, stdio: 'inherit',
    })
    if (result.status !== 0) failed += 1
    console.log('')
  }
} finally {
  vite.kill()
}
console.log(failed ? `${failed}/${selected.length} nhóm E2E có lỗi. Ảnh chụp ở tmp/e2e/` : `Tất cả ${selected.length} nhóm E2E pass.`)
process.exit(failed ? 1 : 0)
