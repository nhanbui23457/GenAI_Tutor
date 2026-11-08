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
assert.equal(process.env.WEEK4_LOCAL_FIXTURE, '1', 'Run via backend/tests/test_browser.py with its isolated PGlite fixture')
const output = fileURLToPath(new URL('../../tmp/week4_upgrade/browser/', import.meta.url))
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
    await page.getByRole('button', { name: /^Tài khoản / }).click()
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
  const initialTitle = 'Ôn tập Tin học tuần 4'
  await field('Tên phiên mới (tùy chọn)').fill(initialTitle)
  const created = responseFor('/learning-sessions', 'POST')
  await button('Phiên mới').click()
  const session = await (await created).json()
  await idle()
  assert.equal(await field('Phiên học').inputValue(), session.id)
  assert.equal(session.title, initialTitle)
  for (const title of ['Tên đổi lần một', 'Tên đổi lần hai']) {
    await button('Đổi tên').click()
    await field('Tên cuộc trò chuyện').fill(title)
    const changed = responseFor(`/learning-sessions/${session.id}/title`, 'PATCH')
    await button('Lưu tên').click()
    assert.equal((await changed).status(), 200)
    await idle()
    assert.ok((await field('Phiên học').locator('option:checked').innerText()).startsWith(title))
  }
  record('create_title_and_rename_twice')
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

  const closed = await page.request.patch(origin + `/api/v1/learning-sessions/${session.id}`, {
    headers, data: { status: 'completed' },
  })
  assert.equal(closed.status(), 200)

  await page.reload()
  await idle()
  assert.equal(await input.isDisabled(), false)
  assert.equal(await button('Kết thúc phiên').count(), 0)
  assert.equal(await button('Tiếp tục trò chuyện').count(), 0)
  record('closed_history_allows_composing_without_unlock_button')
  const stillClosed = await page.request.get(origin + `/api/v1/learning-sessions/${session.id}`, { headers })
  assert.equal((await stillClosed.json()).status, 'completed')
  const beforeResume = await (await page.request.get(origin + `/api/v1/learning-sessions/${session.id}/messages?limit=100`, { headers })).json()
  assert.equal(beforeResume.items.length, 56)
  record('reading_closed_history_does_not_resume')
  let resumePosts = 0
  const resumeRoute = '**/api/v1/learning-sessions/*/resume'
  await page.route(resumeRoute, async (route) => {
    resumePosts += 1
    await route.fetch()
    await route.abort('connectionreset')
  })
  await input.fill('Tin nhắn sau khi mở lại')
  await button('Gửi').click()
  await page.getByRole('alert').waitFor()
  await idle()
  assert.equal(await input.isDisabled(), true)
  assert.equal(resumePosts, 1)
  await page.unroute(resumeRoute)
  await button('Tải lại lịch sử').click()
  await idle()
  assert.equal(await input.isDisabled(), false)
  assert.equal(await input.inputValue(), 'Tin nhắn sau khi mở lại')
  record('lost_resume_response_reconciles_without_retry')
  await input.fill('Tin nhắn sau khi mở lại')
  await button('Gửi').click()
  await idle()
  const afterResume = await (await page.request.get(origin + `/api/v1/learning-sessions/${session.id}/messages?limit=100`, { headers })).json()
  assert.deepEqual(afterResume.items.slice(0, 56), beforeResume.items)
  assert.equal(afterResume.items.length, 58)
  assert.equal(await field('Phiên học').inputValue(), session.id)
  record('resume_appends_same_session_preserving_all_message_fields')
  assert.equal((await page.request.patch(origin + `/api/v1/learning-sessions/${session.id}`, {
    headers, data: { status: 'completed' },
  })).status(), 200)
  await page.reload()
  await idle()
  const resumed = responseFor(`/learning-sessions/${session.id}/resume`, 'POST')
  await input.fill('Nhắn tiếp phiên cũ không cần mở khóa')
  await button('Gửi').click()
  assert.equal((await resumed).status(), 200)
  const resumedBody = await (await resumed).json()
  assert.equal(resumedBody.status, 'active')
  assert.equal(resumedBody.ended_at, null)
  await idle()
  assert.equal(await input.isDisabled(), false)
  record('sending_reopens_old_session_without_extra_user_action')

  for (let i = 0; i < 21; i++) await seedPost('/learning-sessions', { mode: 'free_chat' })
  await page.goto(origin + '/ai-tutor')
  await idle()
  assert.equal(await field('Phiên học').locator('option').count(), 21)
  const moved = await page.request.patch(origin + `/api/v1/learning-sessions/${session.id}/title`, { headers, data: { title: 'Phiên có hoạt động gần nhất' } })
  assert.equal(moved.status(), 200)
  await button('Thêm phiên cũ').click()
  await idle()
  await page.getByRole('status').filter({ hasText: 'được tải lại từ đầu' }).waitFor()
  assert.equal(await field('Phiên học').locator('option').nth(1).getAttribute('value'), session.id)
  record('stale_cursor_restarts_list_with_latest_activity_first')
  await button('Thêm phiên cũ').click()
  await idle()
  assert.equal(await field('Phiên học').locator('option').count(), 23)
  const listedIds = await field('Phiên học').locator('option').evaluateAll((options) => options.map((option) => option.value).filter(Boolean))
  assert.equal(new Set(listedIds).size, 22)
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
  // Latest activity now places the historic session on page one.
  assert.equal(await field('Phiên học').inputValue(), session.id)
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
  await page.goto(origin + `/ai-tutor?session=${session.id}`)
  await idle()
  await page.getByRole('alert').waitFor()
  assert.equal(await history.getByText(question, { exact: true }).count(), 0)
  assert.equal(await button('Đổi tên').count(), 0)
  assert.equal(await button('Tiếp tục trò chuyện').count(), 0)
  assert.equal(await input.isDisabled(), true)
  record('foreign_session_deep_link_exposes_no_history_or_actions')

  for (const path of ['/admin', '/admin/questions', '/admin/lessons', '/students']) {
    await page.goto(origin + path)
    await page.getByRole('alert').filter({ hasText: 'không có quyền' }).waitFor()
    assert.equal(await page.getByRole('note').count(), 0)
  }
  record('student_denied_all_admin_routes')
  await logout()
  await page.goto(origin + '/admin')
  await page.waitForURL((url) => url.pathname === '/login')
  record('anonymous_admin_redirect')
  assert.ok(process.env.WEEK4_ADMIN_EMAIL && process.env.WEEK4_ADMIN_PASSWORD)
  await page.goto(origin + '/login?local_admin_check=1')
  await field('Email').fill(process.env.WEEK4_ADMIN_EMAIL)
  await field('Mật khẩu').fill(process.env.WEEK4_ADMIN_PASSWORD)
  const adminLogin = responseFor('/auth/login', 'POST')
  await button('Đăng nhập').click()
  assert.equal((await adminLogin).status(), 200)
  const adminResult = await (await adminLogin).json()
  assert.equal(adminResult.student.role, 'admin')
  const adminHeaders = { Authorization: 'Bearer ' + adminResult.access_token }
  await page.waitForURL((url) => url.pathname === '/admin')
  for (const path of ['/admin', '/admin/questions', '/admin/lessons', '/students']) {
    const permission = responseFor('/auth/admin', 'GET')
    await page.goto(origin + path)
    assert.equal((await permission).status(), 200)
    await page.getByRole('note').filter({ hasText: 'dữ liệu mẫu' }).waitFor()
  }
  await page.reload()
  await page.getByRole('note').waitFor()
  record('admin_login_four_routes_and_refresh')
  for (const suffix of ['', '/messages']) {
    assert.equal((await page.request.get(origin + `/api/v1/learning-sessions/${session.id}${suffix}`, { headers: adminHeaders })).status(), 404)
  }
  assert.equal((await page.request.post(origin + `/api/v1/learning-sessions/${session.id}/messages/stream`, { headers: adminHeaders, data: { content: 'Unauthorized fixture stream' } })).status(), 404)
  record('admin_cannot_read_or_stream_another_accounts_chat')

  await page.goto(origin + '/ai-tutor?session=' + process.env.WEEK4_MARKDOWN_SESSION)
  await idle()
  await history.getByRole('heading', { name: 'Markdown fixture', exact: true }).waitFor()
  assert.equal(await history.locator('strong').textContent(), 'Bold fixture')
  assert.equal(await history.locator('table').count(), 1)
  assert.equal(await history.locator('script,img').count(), 0)
  assert.equal(await page.evaluate(() => window.markdownUnsafe), undefined)
  const hrefs = await history.locator('a').evaluateAll((links) => links.map((link) => link.getAttribute('href') || ''))
  assert.equal(hrefs.some((href) => /^javascript:/i.test(href)), false)
  await page.setViewportSize({ width: 390, height: 844 })
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
  await page.setViewportSize({ width: 1280, height: 1000 })
  record('tv3_markdown_safe_html_links_tables_and_mobile')

  const streamSession = await page.request.post(origin + '/api/v1/learning-sessions', { headers: adminHeaders, data: { mode: 'free_chat' } })
  assert.equal(streamSession.status(), 201)
  const streamId = (await streamSession.json()).id
  const streamed = await page.evaluate(async (id) => {
    const { api } = await import('/src/lib/api.ts')
    let text = ''
    const final = await api.streamMessage(id, 'Local browser stream once', (delta) => { text += delta })
    return { text, final }
  }, streamId)
  assert.equal(streamed.text, streamed.final.content)
  let storedStream = await (await page.request.get(origin + `/api/v1/learning-sessions/${streamId}/messages`, { headers: adminHeaders })).json()
  assert.equal(storedStream.items.filter((item) => item.role === 'user').length, 1)
  assert.equal(storedStream.items.at(-1).id, streamed.final.id)
  record('real_sse_deltas_done_and_single_database_write')

  let streamRequests = 0
  let fallbackRequests = 0
  page.on('request', (request) => {
    if (request.method() !== 'POST') return
    if (new URL(request.url()).pathname === `/api/v1/learning-sessions/${streamId}/messages/stream`) streamRequests++
    if (new URL(request.url()).pathname === `/api/v1/learning-sessions/${streamId}/messages`) fallbackRequests++
  })
  await page.route(`**/learning-sessions/${streamId}/messages/stream`, async (route) => {
    const saved = await route.fetch()
    assert.equal(saved.status(), 200)
    await route.abort('failed')
  })
  const lostStream = await page.evaluate(async (id) => {
    const { api } = await import('/src/lib/api.ts')
    try { await api.streamMessage(id, 'Stream committed response lost', () => {}); return { uncertain: false } }
    catch (error) { return { uncertain: error.uncertain } }
  }, streamId)
  assert.equal(lostStream.uncertain, true)
  await page.unroute(`**/learning-sessions/${streamId}/messages/stream`)
  storedStream = await (await page.request.get(origin + `/api/v1/learning-sessions/${streamId}/messages`, { headers: adminHeaders })).json()
  assert.equal(storedStream.items.filter((item) => item.content === 'Stream committed response lost').length, 1)
  assert.equal(streamRequests, 1)
  assert.equal(fallbackRequests, 0)
  record('lost_stream_response_after_commit_does_not_retry_or_fallback')

  await logout()
  assert.deepEqual(errors, [])
  record('no_browser_runtime_errors')
  writeFileSync(output + '/frontend-browser-results.json', JSON.stringify({
    status: 'passed', frontend: origin, backend: process.env.API_PROXY_TARGET, database: 'isolated in-memory PGlite',
    completed_at: new Date().toISOString(), browser: 'Chromium (Chrome), headless',
    checks, fault_injection: ['dropped message POST response after server commit', 'dropped resume POST response after server commit', 'GET /auth/me returns 503'],
  }, null, 2) + '\n')
} finally {
  await browser.close()
}
