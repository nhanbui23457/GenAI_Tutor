// Owned, ephemeral PostgreSQL WASM fixture. No DSN, disk database or downloader.
// Real pgvector SQL; this does not stand in for native PostgreSQL/Supabase testing.
import { readFileSync } from 'node:fs'
import { createInterface } from 'node:readline'
import { randomBytes } from 'node:crypto'
import { PGlite } from '@electric-sql/pglite'
import { vector } from '@electric-sql/pglite/vector'
import { PGLiteSocketServer } from '@electric-sql/pglite-socket'

const tables = ['book_series', 'textbook_editions', 'curriculum_topics', 'lessons',
  'source_documents', 'rag_chunks', 'students']
const db = await PGlite.create({ extensions: { vector } })
const evaluationFixture = process.argv.includes('--evaluation-fixture')
const instance = randomBytes(24).toString('hex')
await db.exec('CREATE SCHEMA extensions; CREATE EXTENSION vector WITH SCHEMA extensions')
const schema = readFileSync(new URL('../../../../backend/db/migrations/001_initial_schema.sql', import.meta.url), 'utf8')
for (const name of tables) {
  const statement = schema.match(new RegExp('CREATE TABLE public\\.' + name + ' \\([\\s\\S]*?\\n\\);'))
  if (!statement) throw new Error('Missing fixture table definition')
  await db.exec(statement[0])
}
// Deliberately no knowledge_units or chunk_knowledge_map: core SQL cannot rely on them.
if (evaluationFixture) {
  await db.exec('CREATE TABLE public.week5_fixture_identity (instance TEXT PRIMARY KEY)')
  await db.query('INSERT INTO public.week5_fixture_identity VALUES ($1)', [instance])
}
const versions = (await db.query("SELECT current_setting('server_version') AS postgres, extversion AS pgvector FROM pg_extension WHERE extname='vector'")).rows[0]
let server
let port = null
if (process.argv.includes('--socket')) {
  server = new PGLiteSocketServer({ db, port: 0, host: '127.0.0.1', inspect: false, debug: false })
  await server.start()
  const match = server.getServerConn().match(/:(\d+)$/)
  if (!match) throw new Error('Cannot identify owned fixture port')
  port = Number(match[1])
}
console.log(JSON.stringify({ ready: true, engine: 'PostgreSQL WASM / PGlite', versions, port, in_memory: true,
  evaluation_fixture: evaluationFixture, instance: evaluationFixture ? instance : null }))
const input = createInterface({ input: process.stdin, crlfDelay: Infinity })
for await (const line of input) {
  let request
  try {
    request = JSON.parse(line)
    let result
    if (request.op === 'load') {
      if (evaluationFixture && (request.instance !== instance
          || request.tables.book_series?.length !== 3 || request.tables.textbook_editions?.length !== 5
          || request.tables.source_documents?.length !== 10 || request.tables.rag_chunks?.length !== 449
          || (await db.query('SELECT count(*)::int AS n FROM public.rag_chunks')).rows[0].n !== 0)) {
        throw new Error('Invalid owned evaluation fixture payload')
      }
      if (Object.keys(request.tables).some(t => !tables.includes(t))) throw new Error('Unknown fixture table')
      await db.transaction(async tx => {
        for (const table of tables) {
          for (const row of request.tables[table] || []) {
            const columns = Object.keys(row)
            if (!columns.length || columns.some(c => !/^[a-z_]+$/.test(c))) throw new Error('Invalid column')
            const values = columns.map(c => row[c] !== null && typeof row[c] === 'object' ? JSON.stringify(row[c]) : row[c])
            await tx.query(`INSERT INTO public.${table} (${columns.join(',')}) VALUES (${values.map((_, i) => '$' + (i + 1)).join(',')})`, values)
          }
        }
      })
      result = { loaded: true }
    } else if (request.op === 'fault' && evaluationFixture && request.instance === instance) {
      // Narrow, reversible fault injection on this process's RAM database only.
      // No caller SQL, external connection, file-backed DB or catalog writes.
      const fields = { source_documents: ['verification_status', 'file_checksum'],
        rag_chunks: ['verification_status', 'content_hash', 'content', 'embedding_version'] }
      if (!fields[request.table]?.includes(request.field)) throw new Error('Unsupported fixture fault')
      result = await db.query(`UPDATE public.${request.table} SET ${request.field}=$1 WHERE id=$2 RETURNING id`,
        [request.value, request.id])
      if (result.rows.length !== 1) throw new Error('Fixture fault target missing')
    } else if (request.op === 'query') {
      if (!/^\s*(SELECT|WITH)\b/i.test(request.sql)) throw new Error('Only read queries permitted')
      await db.exec('BEGIN READ ONLY')
      try { result = await db.query(request.sql, request.params || []) }
      finally { await db.exec('ROLLBACK') }
    } else if (request.op === 'close') {
      console.log(JSON.stringify({ closed: true }))
      break
    } else { throw new Error('Unknown operation') }
    console.log(JSON.stringify({ result }))
  } catch (error) {
    // Do not emit SQL, parameters, DSNs or account data in diagnostics.
    console.log(JSON.stringify({ error: 'fixture_operation_failed', sqlstate: error.code || null }))
  }
}
if (server) await server.stop()
await db.close()
