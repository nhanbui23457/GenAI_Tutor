// PostgreSQL chạy trong RAM (PGlite) cho bộ test backend.
// Nạp đủ backend/db/migrations theo thứ tự, không đọc .env, không kết nối Supabase.
// Dùng: node pglite_server.mjs <port>   → in "PGLITE_READY" khi sẵn sàng.
import { readFileSync, readdirSync } from 'node:fs'
import { PGlite } from '@electric-sql/pglite'
import { vector } from '@electric-sql/pglite/vector'
import { PGLiteSocketServer } from '@electric-sql/pglite-socket'

const port = Number(process.argv[2])
if (!Number.isInteger(port) || port < 1024 || port > 65535) throw new Error('Pass a test port')

const migrations = new URL('../../../backend/db/migrations/', import.meta.url)
const db = await PGlite.create({ extensions: { vector } })

// Supabase có sẵn hai role này; migration REVOKE quyền của chúng.
await db.exec(`CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN;`)

// Giống backend/scripts/migrate.py: bảng lịch sử, seed chạy ngay sau 001.
await db.exec(`CREATE TABLE public.schema_migrations (
  filename text PRIMARY KEY, sha256 text NOT NULL,
  applied_at timestamptz NOT NULL DEFAULT clock_timestamp())`)
const seed = new URL('../seeds/001_vertical_slice.sql', migrations)
const files = readdirSync(migrations).filter((f) => /^\d{3}_.*\.sql$/.test(f)).sort()
for (const name of files) {
  try {
    await db.exec(readFileSync(new URL(name, migrations), 'utf8'))
    if (name.startsWith('001_')) await db.exec(readFileSync(seed, 'utf8'))
    await db.query('INSERT INTO public.schema_migrations(filename, sha256) VALUES ($1, $2)', [name, 'test'])
  } catch (error) {
    console.error(`MIGRATION_FAILED ${name}: ${error.message}`)
    process.exit(1)
  }
}

const server = new PGLiteSocketServer({ db, port, host: '127.0.0.1' })
await server.start()
console.log('PGLITE_READY')

async function stop() {
  await server.stop()
  await db.close()
  process.exit(0)
}
process.on('SIGTERM', stop)
process.on('SIGINT', stop)
