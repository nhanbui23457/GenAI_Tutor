// A fresh in-memory PostgreSQL fixture. This script has no remote DB connection.
import { readFileSync } from 'node:fs'
import { PGlite } from '@electric-sql/pglite'
import { PGLiteSocketServer } from '@electric-sql/pglite-socket'

const port = Number(process.argv[2])
if (!Number.isInteger(port) || port < 1024 || port > 65535) throw new Error('Pass a test port')
const db = await PGlite.create()
const schema = readFileSync(new URL('../db/migrations/001_initial_schema.sql', import.meta.url), 'utf8')
// Reuse just the legacy table definitions under test, then apply migration 003
// locally below. No seeds, RAG tables, extensions or Supabase operations.
const names = ['book_series', 'textbook_editions', 'curriculum_topics', 'lessons',
  'knowledge_concepts', 'knowledge_units', 'lesson_knowledge_map', 'students', 'learning_sessions']
for (const name of names) {
  const statement = schema.match(new RegExp('CREATE TABLE public\\.' + name + ' \\([\\s\\S]*?\\n\\);'))
  if (!statement) throw new Error('Missing fixture definition: ' + name)
  await db.exec(statement[0])
}
await db.exec('CREATE TABLE public.exercises (id UUID PRIMARY KEY)')
await db.exec(schema.match(/CREATE TABLE public\.chat_messages \([\s\S]*?\n\);/)[0])
if (!process.argv.includes('--legacy-schema')) {
  await db.exec(readFileSync(new URL('../db/migrations/003_session_history.sql', import.meta.url), 'utf8'))
  await db.exec(readFileSync(new URL('../db/migrations/004_account_roles.sql', import.meta.url), 'utf8'))
}
const server = new PGLiteSocketServer({ db, port, host: '127.0.0.1' })
await server.start()
console.log('WEEK4_TEST_DB_READY')
async function stop() { await server.stop(); await db.close(); process.exit(0) }
process.on('SIGTERM', stop)
process.on('SIGINT', stop)
