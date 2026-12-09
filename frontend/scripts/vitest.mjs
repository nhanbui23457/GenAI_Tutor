// Chạy Vitest với thư mục làm việc đã chuẩn hóa chữ hoa ổ đĩa (Windows).
//
// Terminal của VSCode hay mở ở "d:\..." (chữ thường) trong khi Vitest dùng "D:/...".
// Hai cách viết khiến Vitest nạp module của chính nó hai lần và mọi test lỗi
// "Cannot read properties of undefined (reading 'config')". Phải sửa trước khi
// Vitest khởi động, nên không làm trong vite.config.ts được.
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const cwd = process.cwd().replace(/^[a-z]:/, (drive) => drive.toUpperCase())
const cli = fileURLToPath(new URL('../node_modules/vitest/vitest.mjs', import.meta.url))
  .replace(/^[a-z]:/, (drive) => drive.toUpperCase())

const result = spawnSync(process.execPath, [cli, ...process.argv.slice(2)], { cwd, stdio: 'inherit' })
process.exit(result.status ?? 1)
