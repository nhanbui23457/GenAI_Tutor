// Targeted checks for creation dates and continuing old chats. Local fixture only.
import assert from 'node:assert/strict'
import { randomBytes, randomUUID } from 'node:crypto'
import { mkdirSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const require = createRequire(new URL('../../backend/tests/package.json', import.meta.url))
const { chromium } = require('playwright')
const origin = new URL(process.env.WEEK4_FRONTEND_URL).origin
assert.equal(new URL(origin).hostname, '127.0.0.1')
assert.equal(process.env.WEEK4_LOCAL_FIXTURE, '1')
const output = fileURLToPath(new URL('../../tmp/week4_simple_history/browser/', import.meta.url))
mkdirSync(output, { recursive: true })
const browser = await chromium.launch({ headless: true, channel: process.env.WEEK4_BROWSER_CHANNEL || 'chrome' })
const context = await browser.newContext({ viewport: { width: 1280, height: 1000 }, timezoneId: 'Asia/Bangkok' })
const checks = []
const record = (name) => { checks.push(name); console.log('PASS ' + name) }
const password = randomBytes(24).toString('base64url')
const email = `history-${randomUUID()}@example.com`
const studentName = 'Học sinh kiểm tra lịch sử'

try {
  const page = await context.newPage()
  page.setDefaultTimeout(15000)
  const errors = []
  const posts = []
  page.on('pageerror', (error) => errors.push(error.message))
  page.on('request', (request) => {
    const path = new URL(request.url()).pathname
    if (request.method() === 'POST' && /\/(resume|messages)$/.test(path)) posts.push(path)
  })
  const field = (name) => page.getByLabel(name, { exact: true })
  const button = (name) => page.getByRole('button', { name, exact: true })
  const history = field('Lịch sử trò chuyện')
  const input = field('Tin nhắn gửi gia sư AI')
  const date = field('Ngày giờ tạo cuộc trò chuyện')
  const idle = () => page.waitForFunction(() => document.querySelector('[aria-label="Lịch sử trò chuyện"]')?.getAttribute('aria-busy') === 'false')
  const responseFor = (path, method) => page.waitForResponse((response) =>
    new URL(response.url()).pathname === '/api/v1' + path && response.request().method() === method)
  const createAccount = async (address) => {
    const response = await page.request.post(origin + '/api/v1/auth/register', {
      data: { name: studentName, email: address, password },
    })
    assert.equal(response.status(), 201)
  }
  async function login(address) {
    await page.goto(origin + '/login')
    await field('Email').fill(address)
    await field('Mật khẩu').fill(password)
    const response = responseFor('/auth/login', 'POST')
    await button('Đăng nhập').click()
    assert.equal((await response).status(), 200)
    const result = await (await response).json()
    await page.waitForURL((url) => url.pathname === '/ai-tutor')
    await idle()
    return { Authorization: `Bearer ${result.access_token}` }
  }
  async function logout() {
    await page.getByRole('button', { name: new RegExp(studentName) }).click()
    await button('Đăng xuất').click()
    await page.waitForURL((url) => url.pathname === '/login')
  }
  async function create(title) {
    await field('Tên phiên mới (tùy chọn)').fill(title)
    const response = responseFor('/learning-sessions', 'POST')
    await button('Phiên mới').click()
    assert.equal((await response).status(), 201)
    const session = await (await response).json()
    await idle()
    return session
  }
  async function send(text) {
    await input.fill(text)
    const response = responseFor(`/learning-sessions/${await field('Phiên học').inputValue()}/messages`, 'POST')
    await button('Gửi').click()
    assert.equal((await response).status(), 201)
    await idle()
    await history.getByText(text, { exact: true }).waitFor()
  }
  await createAccount(email)
  const headers = await login(email)
  const get = async (path) => {
    const response = await page.request.get(origin + '/api/v1' + path, { headers })
    assert.equal(response.status(), 200)
    return response.json()
  }
  const session = await create('Phiên kiểm tra ngày tạo')
  const sessionPath = `/learning-sessions/${session.id}`
  async function close(status) {
    const response = await page.request.patch(origin + '/api/v1' + sessionPath, { headers, data: { status } })
    assert.equal(response.status(), 200)
  }
  async function checkDate() {
    assert.equal(await date.getAttribute('datetime'), session.started_at)
    assert.match(await date.innerText(), /02\/01\/2025/)
    assert.match(await date.innerText(), /10:04/)
    assert.match(await field('Phiên học').locator('option:checked').innerText(), /02\/01\/2025/)
    assert.match(await field('Phiên học').locator('option:checked').innerText(), /10:04/)
  }
  assert.equal(await button('Kết thúc phiên').count(), 0)
  assert.equal(await button('Tiếp tục trò chuyện').count(), 0)
  await checkDate()
  record('create_shows_original_day_month_year_hour_minute_without_session_controls')

  for (const title of ['Tên phiên lần một', 'Tên phiên lần hai']) {
    await button('Đổi tên').click()
    await field('Tên cuộc trò chuyện').fill(title)
    const changed = responseFor(sessionPath + '/title', 'PATCH')
    await button('Lưu tên').click()
    assert.equal((await changed).status(), 200)
    await idle()
    assert.ok((await field('Phiên học').locator('option:checked').innerText()).startsWith(title))
    await checkDate()
  }
  record('rename_twice_preserves_creation_date')
  const firstText = 'Tin nhắn ban đầu của phiên cũ'
  const beforeActiveSend = posts.length
  await send(firstText)
  assert.deepEqual(posts.slice(beforeActiveSend), ['/api/v1' + sessionPath + '/messages'])
  await checkDate()
  record('active_session_sends_once_and_keeps_original_creation_date')

  await create('Một phiên khác')
  await close('completed')
  const beforeSelect = posts.length
  await field('Phiên học').selectOption(session.id)
  await idle()
  assert.equal(await input.isDisabled(), false)
  assert.equal((await get(sessionPath)).status, 'completed')
  assert.equal(posts.length, beforeSelect)
  await checkDate()
  const originalMessages = (await get(sessionPath + '/messages?limit=100')).items
  record('select_closed_history_allows_composing_and_does_not_write')

  const beforeContinue = posts.length
  await send('Nhắn tiếp trực tiếp vào phiên cũ')
  assert.deepEqual(posts.slice(beforeContinue), ['/api/v1' + sessionPath + '/resume', '/api/v1' + sessionPath + '/messages'])
  const continued = await get(sessionPath)
  assert.equal(continued.id, session.id)
  assert.equal(continued.started_at, session.started_at)
  assert.equal(continued.status, 'active')
  assert.equal(continued.ended_at, null)
  assert.deepEqual((await get(sessionPath + '/messages?limit=100')).items.slice(0, originalMessages.length), originalMessages)
  await checkDate()
  record('send_reopens_same_session_once_preserving_old_messages_and_creation_time')

  await close('abandoned')
  const beforeReload = posts.length
  await page.reload()
  await idle()
  assert.equal(await input.isDisabled(), false)
  assert.equal(posts.length, beforeReload)
  assert.equal((await get(sessionPath)).status, 'abandoned')
  await send('Tiếp tục phiên cũ có trạng thái abandoned')
  assert.deepEqual(posts.slice(beforeReload), ['/api/v1' + sessionPath + '/resume', '/api/v1' + sessionPath + '/messages'])
  record('reload_abandoned_history_can_send_without_unlocking')

  await close('completed')
  await page.reload()
  await idle()
  const draft = 'Bản nháp giữ lại khi mất phản hồi mở phiên'
  const resumeRoute = '**/api/v1/learning-sessions/*/resume'
  let resumePosts = 0
  await page.route(resumeRoute, async (route) => {
    resumePosts += 1
    assert.equal((await route.fetch()).status(), 200)
    await route.abort('connectionreset')
  })
  const beforeLostResume = posts.length
  const savedBefore = (await get(sessionPath + '/messages?limit=100')).items
  await input.fill(draft)
  await button('Gửi').click()
  await page.getByRole('alert').filter({ hasText: 'Tin nhắn chưa được gửi' }).waitFor()
  await idle()
  assert.equal(resumePosts, 1)
  assert.deepEqual(posts.slice(beforeLostResume), ['/api/v1' + sessionPath + '/resume'])
  assert.equal(await input.inputValue(), draft)
  assert.equal(await button('Gửi').isDisabled(), true)
  assert.equal((await get(sessionPath)).status, 'active')
  assert.deepEqual((await get(sessionPath + '/messages?limit=100')).items, savedBefore)
  record('lost_resume_response_stops_before_message_and_preserves_draft')
  await page.unroute(resumeRoute)
  await button('Tải lại lịch sử').click()
  await idle()
  assert.equal(await input.inputValue(), draft)
  assert.equal(await input.isDisabled(), false)
  assert.equal(posts.length, beforeLostResume + 1)
  await send(draft)
  assert.deepEqual(posts.slice(beforeLostResume), ['/api/v1' + sessionPath + '/resume', '/api/v1' + sessionPath + '/messages'])
  assert.equal((await get(sessionPath + '/messages?limit=100')).items.filter((item) => item.content === draft).length, 1)
  record('manual_send_after_reconciliation_does_not_repeat_resume_or_message')

  const messageRoute = '**/api/v1/learning-sessions/*/messages'
  let messagePosts = 0
  await page.route(messageRoute, async (route) => {
    if (route.request().method() !== 'POST') return route.continue()
    messagePosts += 1
    assert.equal((await route.fetch()).status(), 201)
    await route.abort('connectionreset')
  })
  const lostText = 'Tin đã lưu nhưng bị mất phản hồi'
  await input.fill(lostText)
  await button('Gửi').click()
  await page.getByRole('alert').filter({ hasText: 'tin nhắn đã được lưu hay chưa' }).waitFor()
  await idle()
  assert.equal(messagePosts, 1)
  assert.equal(await button('Gửi').isDisabled(), true)
  await page.unroute(messageRoute)
  const beforeReconcile = posts.length
  await button('Tải lại lịch sử').click()
  await idle()
  assert.equal(posts.length, beforeReconcile)
  assert.equal(await input.inputValue(), '')
  assert.equal(await history.getByText(lostText, { exact: true }).count(), 1)
  assert.equal((await get(sessionPath + '/messages?limit=100')).items.filter((item) => item.content === lostText).length, 1)
  record('lost_message_response_reloads_without_duplicate_or_automatic_resend')

  await page.reload()
  await idle()
  assert.equal(await field('Phiên học').inputValue(), session.id)
  assert.ok((await field('Phiên học').locator('option:checked').innerText()).startsWith('Tên phiên lần hai'))
  await history.getByText(firstText, { exact: true }).waitFor()
  await checkDate()
  record('f5_preserves_title_date_and_messages')
  await logout()
  await login(email)
  assert.equal(await field('Phiên học').inputValue(), session.id)
  await history.getByText(firstText, { exact: true }).waitFor()
  await checkDate()
  await send('Nhắn tiếp sau khi đăng xuất và đăng nhập lại')
  await checkDate()
  record('logout_login_preserves_chat_and_allows_continuing')

  await page.screenshot({ path: output + '/desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
  await page.screenshot({ path: output + '/mobile.png', fullPage: true })
  record('creation_date_and_controls_fit_mobile')

  await logout()
  const secondEmail = `history-other-${randomUUID()}@example.com`
  await createAccount(secondEmail)
  await login(secondEmail)
  const beforeForeign = posts.length
  await page.goto(origin + '/ai-tutor?session=' + session.id)
  await idle()
  await page.getByRole('alert').waitFor()
  assert.equal(await input.isDisabled(), true)
  assert.equal(await history.getByText(firstText, { exact: true }).count(), 0)
  assert.equal(await button('Đổi tên').count(), 0)
  assert.equal(posts.length, beforeForeign)
  record('foreign_session_cannot_read_resume_or_send')
  assert.deepEqual(errors, [])
  record('no_browser_runtime_errors')
  writeFileSync(output + '/results.json', JSON.stringify({ status: 'PASS', checks,
    count: checks.length, database: 'isolated in-memory PGlite',
    completed_at: new Date().toISOString(), source_database_connected: false,
    source_database_written: false, full_backend_suite_rerun: false,
    full_browser_suite_rerun: false }, null, 2) + '\n')
} finally {
  await browser.close()
}
