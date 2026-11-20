// Explicitly authorized development rollout only; credentials arrive via stdin.
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
const require = createRequire(new URL('../../backend/tests/package.json', import.meta.url))
const { chromium } = require('playwright')
assert.equal(process.env.WEEK4_LIVE_PROJECT_REF, 'ttdjkownobhnelojuvel')
const origin = new URL(process.env.WEEK4_FRONTEND_URL).origin
assert.equal(new URL(origin).hostname, '127.0.0.1')
const credentials = JSON.parse(readFileSync(0, 'utf8'))
const output = fileURLToPath(new URL('../../tmp/week4_backup_restore/live-browser/', import.meta.url))
mkdirSync(output, { recursive: true })
const checks = []
const record = (name) => { checks.push(name); console.log('PASS ' + name) }
const report = { project_reference: process.env.WEEK4_LIVE_PROJECT_REF, checks, status: 'RUNNING' }
const browser = await chromium.launch({ headless: true, channel: 'chrome' })
let page
let checkpoint = 'startup'
try {
  page = await browser.newPage({ viewport: { width: 1280, height: 1000 }, timezoneId: 'Asia/Bangkok' })
  page.setDefaultTimeout(20000)
  const runtimeErrors = []
  page.on('pageerror', () => runtimeErrors.push('pageerror'))
  const field = (name) => page.getByLabel(name, { exact: true })
  const button = (name) => page.getByRole('button', { name, exact: true })
  const responseFor = (path, method) => page.waitForResponse((r) => new URL(r.url()).pathname === '/api/v1' + path && r.request().method() === method)
  const idle = () => page.waitForFunction(() => document.querySelector('[aria-label="Lịch sử trò chuyện"]')?.getAttribute('aria-busy') === 'false')
  async function login(email, password, destination, role) {
    checkpoint = 'login_' + role + '_form'
    // A fresh navigation clears the previous account's protected-page return
    // location; reloading the same /login preserves React Router history state.
    await page.goto(origin + '/login?rollout_login=' + Date.now())
    await field('Email').fill(email)
    await field('Mật khẩu').fill(password)
    const response = responseFor('/auth/login', 'POST')
    await button('Đăng nhập').click()
    assert.equal((await response).status(), 200)
    const body = await (await response).json()
    assert.equal(body.student.role, role)
    checkpoint = 'login_' + role + '_destination'
    await page.waitForURL((url) => url.pathname === destination)
    if (role === 'admin') await page.getByRole('heading', { name: 'Khu vực quản lý', exact: true }).waitFor()
    else await idle()
    return { Authorization: 'Bearer ' + body.access_token }
  }
  async function logout() {
    checkpoint = 'logout_menu'
    await page.getByRole('button', { name: /^Tài khoản / }).click()
    await button('Đăng xuất').click()
    checkpoint = 'logout_destination'
    await page.waitForURL((url) => url.pathname === '/login')
    assert.equal(await page.evaluate(() => sessionStorage.getItem('genai-access-token')), null)
  }
  if (process.env.WEEK4_LIVE_CASE === 'admin_switch') {
    const created = await page.request.post(origin + '/api/v1/auth/register', { data: { name: 'Kiểm tra triển khai', email: credentials.student_email, password: credentials.student_password } })
    assert.equal(created.status(), 201)
    report.temporary_student_id = (await created.json()).student.id
    const studentHeaders = await login(credentials.student_email, credentials.student_password, '/ai-tutor', 'student')
    const sessionResponse = await page.request.post(origin + '/api/v1/learning-sessions', { headers: studentHeaders, data: { mode: 'free_chat' } })
    assert.equal(sessionResponse.status(), 201)
    const session = await sessionResponse.json()
    report.temporary_session_id = session.id
    await logout()
    const adminHeaders = await login(credentials.admin_email, credentials.admin_password, '/admin', 'admin')
    checkpoint = 'cross_account_privacy'
    assert.equal((await page.request.get(origin + `/api/v1/learning-sessions/${session.id}`, { headers: adminHeaders })).status(), 404)
    assert.equal((await page.request.get(origin + `/api/v1/learning-sessions/${session.id}/messages`, { headers: adminHeaders })).status(), 404)
    record('admin_does_not_read_another_accounts_private_chat')
    await page.setViewportSize({ width: 390, height: 844 })
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
    assert.deepEqual(runtimeErrors, [])
    record('mobile_layout_and_browser_runtime_pass')
  } else {
  await page.goto(origin + '/admin')
  await page.waitForURL((url) => url.pathname === '/login')
  record('anonymous_admin_redirects_to_login')
  let adminHeaders = await login(credentials.admin_email, credentials.admin_password, '/admin', 'admin')
  assert.equal((await page.request.get(origin + '/api/v1/auth/admin', { headers: adminHeaders })).status(), 200)
  record('admin_login_role_and_destination')
  for (const route of ['/admin', '/admin/questions', '/admin/lessons', '/students']) {
    const permission = responseFor('/auth/admin', 'GET')
    await page.goto(origin + route)
    assert.equal((await permission).status(), 200)
    await page.getByRole('note').filter({ hasText: 'dữ liệu mẫu' }).waitFor()
    assert.equal(await page.getByRole('alert').count(), 0)
  }
  record('all_four_admin_routes_verify_server_permission')
  await page.reload()
  await page.getByRole('note').waitFor()
  await page.getByRole('button', { name: /^Tài khoản / }).click()
  await page.getByRole('link', { name: 'Quản trị', exact: true }).click()
  await page.getByRole('heading', { name: 'Khu vực quản lý', exact: true }).waitFor()
  record('admin_refresh_and_navigation')
  await logout()
  await page.goto(origin + '/admin/lessons')
  await page.waitForURL((url) => url.pathname === '/login')
  record('logout_removes_admin_access')

  await page.goto(origin + '/register')
  await field('Họ và tên').fill('Kiểm tra triển khai')
  await field('Email').fill(credentials.student_email)
  await field('Mật khẩu').fill(credentials.student_password)
  await field('Xác nhận mật khẩu').fill(credentials.student_password)
  const registered = responseFor('/auth/register', 'POST')
  await button('Đăng ký').click()
  assert.equal((await registered).status(), 201)
  const createdStudent = (await (await registered).json()).student
  assert.equal(createdStudent.role, 'student')
  report.temporary_student_id = createdStudent.id
  await page.waitForURL((url) => url.pathname === '/login')
  record('registration_persists_student_account_via_real_api')
  const studentHeaders = await login(credentials.student_email, credentials.student_password, '/ai-tutor', 'student')
  record('student_login_uses_student_role_and_chat_destination')
  for (const route of ['/admin', '/admin/questions', '/admin/lessons', '/students']) {
    await page.goto(origin + route)
    await page.getByRole('alert').filter({ hasText: 'không có quyền' }).waitFor()
    assert.equal(await page.getByRole('note').count(), 0)
  }
  assert.equal((await page.request.get(origin + '/api/v1/auth/admin', { headers: studentHeaders })).status(), 403)
  record('student_cannot_access_admin_routes_or_api')

  await page.goto(origin + '/ai-tutor')
  await idle()
  await field('Tên phiên mới (tùy chọn)').fill('Kiểm tra triển khai Tuần 4')
  const newSession = responseFor('/learning-sessions', 'POST')
  await button('Phiên mới').click()
  assert.equal((await newSession).status(), 201)
  const session = await (await newSession).json()
  report.temporary_session_id = session.id
  await idle()
  const date = field('Ngày giờ tạo cuộc trò chuyện')
  assert.equal(await date.getAttribute('datetime'), session.started_at)
  await button('Đổi tên').click()
  await field('Tên cuộc trò chuyện').fill('Tên phiên đã đổi trên Database')
  const renamed = responseFor(`/learning-sessions/${session.id}/title`, 'PATCH')
  await button('Lưu tên').click()
  assert.equal((await renamed).status(), 200)
  await idle()
  assert.equal(await date.getAttribute('datetime'), session.started_at)
  record('create_and_rename_preserve_original_creation_time')
  const history = field('Lịch sử trò chuyện')
  const input = field('Tin nhắn gửi gia sư AI')
  const firstText = 'Tin kiểm tra lưu lịch sử triển khai Tuần 4'
  await input.fill(firstText)
  const firstSent = responseFor(`/learning-sessions/${session.id}/messages`, 'POST')
  await button('Gửi').click()
  assert.equal((await firstSent).status(), 201)
  await idle()
  await page.reload()
  await idle()
  await history.getByText(firstText, { exact: true }).waitFor()
  record('message_persists_after_f5_on_real_database')
  assert.equal((await page.request.patch(origin + `/api/v1/learning-sessions/${session.id}`, { headers: studentHeaders, data: { status: 'completed' } })).status(), 200)
  await page.reload()
  await idle()
  assert.equal(await input.isDisabled(), false)
  await input.fill('Nhắn tiếp phiên đã đóng trong kiểm tra triển khai')
  const resumed = responseFor(`/learning-sessions/${session.id}/resume`, 'POST')
  const continued = responseFor(`/learning-sessions/${session.id}/messages`, 'POST')
  await button('Gửi').click()
  assert.equal((await resumed).status(), 200)
  assert.equal((await continued).status(), 201)
  await idle()
  assert.equal(await field('Phiên học').inputValue(), session.id)
  assert.equal(await date.getAttribute('datetime'), session.started_at)
  const messages = await (await page.request.get(origin + `/api/v1/learning-sessions/${session.id}/messages`, { headers: studentHeaders })).json()
  assert.equal(messages.items.filter((m) => m.role === 'user').length, 2)
  record('closed_history_reopens_and_sends_without_unlock_button')
  await logout()
  await login(credentials.student_email, credentials.student_password, '/ai-tutor', 'student')
  assert.equal(await field('Phiên học').inputValue(), session.id)
  await history.getByText(firstText, { exact: true }).waitFor()
  record('logout_login_retains_real_chat_history')
  await logout()
  adminHeaders = await login(credentials.admin_email, credentials.admin_password, '/admin', 'admin')
  assert.equal((await page.request.get(origin + `/api/v1/learning-sessions/${session.id}`, { headers: adminHeaders })).status(), 404)
  assert.equal((await page.request.get(origin + `/api/v1/learning-sessions/${session.id}/messages`, { headers: adminHeaders })).status(), 404)
  record('admin_does_not_read_another_accounts_private_chat')
  await page.setViewportSize({ width: 390, height: 844 })
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
  assert.deepEqual(runtimeErrors, [])
  record('mobile_layout_and_browser_runtime_pass')
  }
  report.status = 'PASS'
} catch (error) {
  report.status = 'FAIL'
  report.error_type = error.name
  report.checkpoint = checkpoint
  report.page_path = page ? new URL(page.url()).pathname : null
  // Playwright error messages may contain form values. Never print them.
  console.error('FAIL live_browser_check_after_' + checks.length)
  process.exitCode = 1
} finally {
  report.count = checks.length
  report.completed_at = new Date().toISOString()
  writeFileSync(output + '/results.json', JSON.stringify(report, null, 2) + '\n')
  await browser.close()
}
