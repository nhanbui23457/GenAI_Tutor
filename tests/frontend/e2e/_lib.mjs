// Dùng chung cho các E2E trong thư mục này.
// - Mượn Playwright đã cài ở tests/backend (không thêm dependency cho frontend).
// - Chỉ chạy với frontend trên 127.0.0.1.
// - API được giả lập ngay trong trình duyệt bằng page.route('/api/v1/**'): không request nào tới backend hay Supabase.
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { PNG, adminRoutes, adminSeed, catalog } from './_admin-mock.mjs'
import { LESSON_SEED } from './_fixtures.mjs'
import { studentRoutes, studentSeed } from './_student-mock.mjs'

const require = createRequire(new URL('../../backend/package.json', import.meta.url))
const { chromium } = require('playwright')

export const origin = new URL(process.env.E2E_FRONTEND_URL || 'http://127.0.0.1:5173').origin
assert.equal(new URL(origin).hostname, '127.0.0.1', 'E2E chỉ chạy với frontend local (127.0.0.1)')
export const outputDir = fileURLToPath(new URL('../../../tmp/e2e/', import.meta.url))
mkdirSync(outputDir, { recursive: true })

/** Mở trình duyệt: ưu tiên kênh trong E2E_BROWSER_CHANNEL, rồi Chrome, rồi Edge. */
export async function launch() {
  const channels = [process.env.E2E_BROWSER_CHANNEL, 'chrome', 'msedge'].filter(Boolean)
  let lastError
  for (const channel of channels) {
    try { return await chromium.launch({ headless: process.env.E2E_HEADED !== '1', channel }) } catch (error) { lastError = error }
  }
  throw lastError
}

/** Chạy một nhóm kiểm tra; mỗi check độc lập, lỗi thì chụp ảnh và chạy tiếp. Trả exit code. */
export async function suite(name, register) {
  const browser = await launch()
  const results = []
  const checks = []
  register((id, title, fn, options = {}) => checks.push({ id, title, fn, options }))
  for (const check of checks) {
    const context = await browser.newContext({ viewport: check.options.viewport ?? { width: 1280, height: 900 } })
    const page = await context.newPage()
    page.setDefaultTimeout(10000)
    const pageErrors = []
    page.on('pageerror', (error) => pageErrors.push(error.message))
    try {
      await check.fn({ page, context, pageErrors })
      assert.deepEqual(pageErrors, [], 'Có lỗi JavaScript trên trang')
      results.push({ id: check.id, ok: true })
      console.log(`PASS ${check.id} ${check.title}`)
    } catch (error) {
      const shot = `${outputDir}${name}-${check.id}.png`
      await page.screenshot({ path: shot, fullPage: true }).catch(() => {})
      results.push({ id: check.id, ok: false, error: error.message })
      console.log(`FAIL ${check.id} ${check.title}\n     ${error.message.split('\n')[0]}\n     ảnh: ${shot}`)
    } finally {
      await context.close()
    }
  }
  await browser.close()
  const failed = results.filter((item) => !item.ok).length
  console.log(`[${name}] ${results.length - failed}/${results.length} pass`)
  return failed ? 1 : 0
}

/* ------------------------------------------------------------------ */
/* API giả lập                                                          */
/* ------------------------------------------------------------------ */

export const LESSONS = LESSON_SEED

const now = () => new Date().toISOString()
export const uniqueEmail = (prefix = 'e2e') => `${prefix}-${randomUUID()}@example.com`

function makeStudent(name, email, role = 'student') {
  return { id: randomUUID(), email, name, avatar_url: null, created_at: now(), role }
}

/**
 * Gắn API giả vào context. options:
 *  - users: [{ name, email, password, role, grade }] tạo sẵn
 *  - offline: true → mọi request API bị ngắt (giả lập backend tắt)
 *  - practiceReady: true → bài A1-B1 có câu luyện tập đã duyệt
 * Trả về đối tượng state để test đọc lại (requests, unmocked, users...).
 */
export async function mockApi(context, options = {}) {
  const state = {
    users: new Map(),
    tokens: new Map(),
    sessions: new Map(),
    requests: [],
    calls: [],
    unmocked: [],
    profiles: new Map(),
    practiceReady: !!options.practiceReady,
    admin: adminSeed(),
    student: studentSeed(),
    practiceCurriculum: !!options.practiceReady,
  }
  for (const user of options.users ?? []) addUser(state, user)

  await context.route('**/api/v1/**', async (route) => {
    const request = route.request()
    const url = new URL(request.url())
    const path = url.pathname.replace(/^\/api\/v1/, '')
    const method = request.method()
    state.requests.push(`${method} ${path}`)
    if (options.offline) return route.abort('connectionrefused')
    const body = request.postData() ? JSON.parse(request.postData()) : null
    state.calls.push({ method, path, body })
    const token = (request.headers().authorization ?? '').replace(/^Bearer /, '')
    const me = state.tokens.get(token)
    const send = (status, payload) => route.fulfill({ status, contentType: 'application/json', body: payload === undefined ? '' : JSON.stringify(payload) })

    const handler = findHandler(method, path)
    if (!handler) {
      state.unmocked.push(`${method} ${path}`)
      console.log(`     WARN API chưa giả lập: ${method} ${path}`)
      return send(404, { detail: 'Not mocked' })
    }
    return handler({ state, body, me, url, path, method, send, options, route })
  })
  return state
}

export function addUser(state, { name = 'Học sinh E2E', email = uniqueEmail(), password = 'MatKhau123!', role = 'student', grade = null } = {}) {
  const student = makeStudent(name, email, role)
  state.users.set(email, { student, password, active: true, note: null })
  state.profiles.set(student.id, { name, grade_level: grade, school: '' })
  return { student, email, password }
}

const needLogin = (fn) => (ctx) => (ctx.me ? fn(ctx) : ctx.send(401, { detail: 'Not authenticated' }))

const routes = [
  ['POST', /^\/auth\/register$/, ({ state, body, send }) => {
    if (state.users.has(body.email)) return send(409, { detail: 'Email đã được sử dụng.' })
    const { student } = addUser(state, { name: body.name, email: body.email, password: body.password })
    return send(201, { student })
  }],
  ['POST', /^\/auth\/login$/, ({ state, body, send }) => {
    const user = state.users.get(body.email)
    if (!user || !user.active || user.password !== body.password) return send(401, { detail: { code: 'invalid_credentials', message: 'Email hoặc mật khẩu không đúng.' } })
    const token = randomUUID()
    state.tokens.set(token, user.student)
    return send(200, { access_token: token, token_type: 'bearer', expires_in: 3600, student: user.student })
  }],
  ['GET', /^\/auth\/me$/, needLogin(({ me, send }) => send(200, me))],
  ['GET', /^\/auth\/admin$/, needLogin(({ me, send }) => (me.role === 'admin' ? send(200, me) : send(403, { detail: 'Forbidden' })))],
  ['POST', /^\/auth\/change-password$/, needLogin(({ state, me, body, send }) => {
    const user = [...state.users.values()].find((item) => item.student.id === me.id)
    if (user.password !== body.current_password) return send(401, { detail: { code: 'current_password_invalid', message: 'Mật khẩu hiện tại không đúng.' } })
    user.password = body.new_password
    for (const [token, student] of state.tokens) if (student.id === me.id) state.tokens.delete(token)
    return send(204)
  })],
  ['GET', /^\/profile$/, needLogin(({ state, me, send }) => send(200, state.profiles.get(me.id)))],
  ['PATCH', /^\/profile$/, needLogin(({ state, me, body, send }) => {
    state.profiles.set(me.id, body)
    me.name = body.name
    return send(200, body)
  })],
  ['GET', /^\/lessons$/, ({ state, url, send }) => send(200, catalog(state).filter((lesson) => lesson.grade_level === Number(url.searchParams.get('grade_level'))))],
  ['GET', /^\/lessons\/([^/]+)$/, ({ state, path, send }) => {
    const lesson = catalog(state).find((item) => item.id === decodeURIComponent(path.split('/')[2]))
    return lesson ? send(200, lesson) : send(404, { detail: 'Không tìm thấy bài học.' })
  }],
  ['GET', /^\/lessons\/[^/]+\/knowledge-units$/, ({ send }) => send(200, [])],
  ['GET', /^\/curriculum\/images\/[^/]+$/, ({ route }) => route.fulfill({ status: 200, contentType: 'image/png', body: PNG })],
  ['GET', /^\/curriculum\/(\d)\/([^/]+)\/([^/]+)$/, ({ state, path, send }) => {
    const [, , grade, series, code] = path.split('/')
    const lesson = LESSONS.find((item) => item.grade_level === Number(grade) && item.series_code === series && item.code === decodeURIComponent(code))
    if (!lesson) return send(404, { detail: 'Không có bài này.' })
    return send(200, {
      grade_level: lesson.grade_level, series_code: lesson.series_code, lesson_code: lesson.code, topic_code: lesson.topic_code, title: lesson.title,
      section_count: 1, practice_lesson_id: state.practiceCurriculum ? lesson.id : null, workbook_question_count: state.student.workbook.get(`${grade}:${series}:${lesson.code}`)?.length ?? 0, workbook_auto_count: 0,
      workbook_source_kind: 'VBT', page_start: 4, page_end: 6, document_url: null, cover_image_url: null,
      sections: [{ id: 's1', title: 'Máy tính gồm những gì?', content: 'Máy tính có màn hình, bàn phím, chuột và thân máy.', content_type: 'theory', source_title: 'SGK', page_start: 4, page_end: 5 }],
      content_md: '## Ghi nhớ\nMáy tính có **màn hình**, **bàn phím**, **chuột** và **thân máy**.',
    })
  }],
  ...studentRoutes,
  ...adminRoutes,
]

function findHandler(method, path) {
  return routes.find(([m, pattern]) => m === method && pattern.test(path))?.[2]
}

/* ------------------------------------------------------------------ */
/* Thao tác hay dùng                                                    */
/* ------------------------------------------------------------------ */

export async function loginUi(page, email, password) {
  await page.goto(origin + '/login')
  await page.getByLabel('Email').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill(password)
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
}

/** Đăng nhập + đã chọn lớp (để không hiện popup chọn lớp). */
export async function loggedIn(context, page, { role = 'student', grade = 3, name } = {}) {
  const api = await mockApi(context)
  const user = addUser(api, { role, grade: role === 'admin' ? null : grade, name: name ?? (role === 'admin' ? 'Cô Quản Trị' : 'Bé Na') })
  await loginUi(page, user.email, user.password)
  await page.waitForURL((url) => url.pathname !== '/login')
  return { api, user }
}

/** Body của request gần nhất khớp "METHOD /path" (path là chuỗi hoặc RegExp). */
export function lastCall(api, method, path) {
  const calls = api.calls.filter((call) => call.method === method && (path instanceof RegExp ? path.test(call.path) : call.path === path))
  return calls.at(-1)
}

/** Bấm nút sẽ hiện window.confirm: accept=true đồng ý, false hủy. */
export async function confirmAnd(page, accept, action) {
  const answered = new Promise((resolve) => page.once('dialog', async (dialog) => { resolve(dialog.message()); await (accept ? dialog.accept() : dialog.dismiss()) }))
  await action()
  return answered
}

export async function expectPath(page, pathname) {
  await page.waitForURL((url) => url.pathname === pathname)
}

export { assert }
