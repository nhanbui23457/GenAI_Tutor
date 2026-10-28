// Runs against the local demo backend only; creates uniquely named test accounts.
// Uses the existing backend test dependency instead of adding production packages.
import assert from 'node:assert/strict'
import { randomUUID, randomBytes } from 'node:crypto'
import { mkdirSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const require = createRequire(new URL('../../backend/tests/package.json', import.meta.url))
const { chromium } = require('playwright')
const origin = new URL(process.env.WEEK4_FRONTEND_URL || 'http://127.0.0.1:5173').origin
assert.equal(new URL(origin).hostname, '127.0.0.1', 'This check is local only')
const output = fileURLToPath(new URL('../../docs/week4/', import.meta.url))
mkdirSync(output, { recursive: true })
const browser = await chromium.launch({ headless: true, channel: process.env.WEEK4_BROWSER_CHANNEL || 'chrome' })
const checks = []
const record = (check) => { checks.push(check); console.log('PASS ' + check) }
const email = `week4-ui-${randomUUID()}@example.com`
const password = randomBytes(24).toString('base64url')
const name = 'Học sinh tích hợp'

try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 1000 } })
  page.setDefaultTimeout(15000)
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))
  const field = (label) => page.getByLabel(label, { exact: true })
  const button = (label) => page.getByRole('button', { name: label, exact: true })
  const history = field('Lịch sử trò chuyện')
  const input = field('Tin nhắn gửi gia sư AI')
  const responseFor = (path, method) => page.waitForResponse((response) =>
    new URL(response.url()).pathname === '/api/v1' + path && response.request().method() === method)
  const idle = () => page.waitForFunction(() => document.querySelector('[aria-label="Lịch sử trò chuyện"]')?.getAttribute('aria-busy') === 'false')
  async function register(accountEmail) {
    await page.goto(origin + '/register')
    await field('Họ và tên').fill(name)
    await field('Email').fill(accountEmail)
    await page.getByRole('combobox').selectOption('3')
    await field('Mật khẩu').fill(password)
    await field('Xác nhận mật khẩu').fill(password)
    const result = responseFor('/auth/register', 'POST')
    await button('Đăng ký').click()
    return result
  }
  async function login() {
    await page.goto(origin + '/login')
    await field('Email').fill(email)
    await field('Mật khẩu').fill(password)
    const result = responseFor('/auth/login', 'POST')
    await button('Đăng nhập').click()
    assert.equal((await result).status(), 200)
    const logged = await (await result).json()
    await page.waitForURL((url) => url.pathname === '/ai-tutor')
    await idle()
    return logged.access_token
  }
  async function logout() {
    await page.getByRole('button', { name: new RegExp(name) }).click()
    await button('Đăng xuất').click()
    await page.waitForURL((url) => url.pathname === '/login')
    assert.equal(await page.evaluate(() => sessionStorage.getItem('genai-access-token')), null)
  }

  await page.goto(origin + '/ai-tutor')
  await page.waitForURL((url) => url.pathname === '/login')
  record('protected_chat_redirect')
  const registered = await register(email)
  assert.equal(registered.status(), 201)
  assert.deepEqual(Object.keys(registered.request().postDataJSON()).sort(), ['email', 'name', 'password'])
  await page.waitForURL((url) => url.pathname === '/login')
  assert.equal(await field('Email').inputValue(), email)
  record('register_real_api_and_email_prefill')

  assert.equal((await register(email)).status(), 409)
  await page.getByRole('alert').waitFor()
  record('duplicate_email_error')
  await page.goto(origin + '/login')
  await field('Email').fill(email)
  await field('Mật khẩu').fill(randomBytes(20).toString('hex'))
  const denied = responseFor('/auth/login', 'POST')
  await button('Đăng nhập').click()
  assert.equal((await denied).status(), 401)
  await page.getByRole('alert').waitFor()
  record('wrong_password_error')

  const token = await login()
  await page.getByRole('button', { name: new RegExp(name) }).waitFor()
  record('login_and_authenticated_profile')
  const headers = { Authorization: `Bearer ${token}` }
  async function seedPost(path, data) {
    const response = await page.request.post(origin + '/api/v1' + path, { headers, data })
    assert.equal(response.status(), 201)
    return response.json()
  }
  const created = responseFor('/learning-sessions', 'POST')
  await button('Phiên mới').click()
  const session = await (await created).json()
  await idle()
  assert.equal(await field('Phiên học').inputValue(), session.id)
  const question = 'Máy tính gồm những bộ phận nào?'
  await input.fill(question)
  const sent = responseFor(`/learning-sessions/${session.id}/messages`, 'POST')
  await button('Gửi').click()
  const reply = await (await sent).json()
  assert.equal(reply.reply_mode, 'demo')
  await history.getByText(question, { exact: true }).waitFor()
  await history.getByText('Phản hồi thử nghiệm', { exact: true }).waitFor()
  record('create_send_and_backend_demo_label')

  await page.reload()
  await history.getByText(question, { exact: true }).waitFor()
  await idle()
  record('reload_restores_selected_history')

  // Deliver the POST to the real backend, then drop only its response.
  // The UI must stop automatic retries and reconcile saved history.
  let droppedPosts = 0
  const messageRoute = '**/api/v1/learning-sessions/*/messages'
  await page.route(messageRoute, async (route) => {
    if (route.request().method() === 'POST') {
      droppedPosts += 1
      await route.fetch()
      await route.abort('connectionreset')
    } else await route.continue()
  })
  const uncertainText = 'Tin kiểm tra mất phản hồi sau khi máy chủ đã lưu.'
  await input.fill(uncertainText)
  await button('Gửi').click()
  await page.getByRole('alert').filter({ hasText: 'Chưa xác định' }).waitFor()
  assert.equal(await button('Gửi').isDisabled(), true)
  assert.equal(droppedPosts, 1)
  await page.unroute(messageRoute)
  await button('Tải lại lịch sử').click()
  await history.getByText(uncertainText, { exact: true }).waitFor()
  await idle()
  assert.equal(await history.getByText(uncertainText, { exact: true }).count(), 1)
  assert.equal(await input.inputValue(), '')
  record('lost_post_response_requires_history_review_without_duplicate')

  // Seed enough real messages to cross the server's 50-message page boundary.
  for (let i = 0; i < 26; i++) await seedPost(`/learning-sessions/${session.id}/messages`, { content: `Kiểm tra phân trang ${i + 1}` })
  await page.reload()
  await idle()
  assert.equal(await history.getByText(question, { exact: true }).count(), 0)
  await button('Tin nhắn cũ hơn').click()
  await history.getByText(question, { exact: true }).waitFor()
  await idle()
  const content = await history.innerText()
  assert.ok(content.indexOf(question) < content.indexOf('Kiểm tra phân trang 26'))
  assert.equal(await history.getByText('Phản hồi thử nghiệm', { exact: true }).count(), 28)
  record('message_pagination_prepends_older_records')

  const closed = responseFor(`/learning-sessions/${session.id}`, 'PATCH')
  await button('Kết thúc phiên').click()
  assert.equal((await closed).status(), 200)
  await page.getByText('Phiên học đã kết thúc. Em có thể mở phiên mới.', { exact: true }).waitFor()
  assert.equal(await input.isDisabled(), true)
  record('closed_session_blocks_send')

  for (let i = 0; i < 21; i++) await seedPost('/learning-sessions', { mode: 'free_chat' })
  await page.goto(origin + '/ai-tutor')
  await idle()
  assert.equal(await field('Phiên học').locator('option').count(), 21)
  await button('Thêm phiên cũ').click()
  await idle()
  assert.equal(await field('Phiên học').locator('option').count(), 23)
  await field('Phiên học').selectOption(session.id)
  await idle()
  await button('Tin nhắn cũ hơn').click()
  await history.getByText(question, { exact: true }).waitFor()
  await idle()
  record('session_pagination_and_switch_history')

  await page.screenshot({ path: output + '/frontend-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
  await page.screenshot({ path: output + '/frontend-mobile.png', fullPage: true })
  await page.setViewportSize({ width: 1280, height: 1000 })
  record('mobile_no_horizontal_overflow')

  await page.route('**/api/v1/auth/me', (route) => route.fulfill({ status: 503, json: { detail: { message: 'Máy chủ thử nghiệm tạm thời không khả dụng.' } } }))
  await page.reload()
  await page.getByRole('alert').waitFor()
  assert.equal(new URL(page.url()).pathname, '/ai-tutor')
  assert.equal(await page.evaluate(() => Boolean(sessionStorage.getItem('genai-access-token'))), true)
  await page.unroute('**/api/v1/auth/me')
  await button('Thử lại').click()
  await idle()
  record('profile_503_preserves_login_and_supports_retry')

  await logout()
  await login()
  await button('Thêm phiên cũ').click()
  await idle()
  await field('Phiên học').selectOption(session.id)
  await idle()
  await button('Tin nhắn cũ hơn').click()
  await history.getByText(question, { exact: true }).waitFor()
  record('logout_clears_token_and_login_restores_history')

  await page.evaluate(() => sessionStorage.setItem('genai-access-token', 'invalid-test-value'))
  await page.reload()
  await page.waitForURL((url) => url.pathname === '/login')
  assert.equal(await page.evaluate(() => sessionStorage.getItem('genai-access-token')), null)
  await page.getByText('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', { exact: true }).waitFor()
  record('server_401_clears_login_and_redirects')
  await login()
  await page.evaluate(() => sessionStorage.setItem('genai-token-expires-at', String(Date.now() - 1)))
  await page.reload()
  await page.waitForURL((url) => url.pathname === '/login')
  record('expired_token_redirect')

  const secondEmail = `week4-ui-${randomUUID()}@example.com`
  assert.equal((await register(secondEmail)).status(), 201)
  await page.waitForURL((url) => url.pathname === '/login')
  await field('Mật khẩu').fill(password)
  await button('Đăng nhập').click()
  await page.waitForURL((url) => url.pathname === '/ai-tutor')
  await idle()
  assert.equal(await field('Phiên học').locator('option').count(), 1)
  assert.equal(await history.getByText(question, { exact: true }).count(), 0)
  record('new_account_has_no_other_student_history')
  await logout()
  assert.deepEqual(errors, [])
  record('no_browser_runtime_errors')
  writeFileSync(output + '/frontend-browser-results.json', JSON.stringify({
    status: 'passed', frontend: origin, backend: 'http://127.0.0.1:8001',
    completed_at: new Date().toISOString(), browser: 'Chromium (Chrome), headless',
    checks, fault_injection: ['dropped POST response after server commit', 'GET /auth/me returns 503'],
  }, null, 2) + '\n')
} finally {
  await browser.close()
}
