import assert from 'node:assert/strict'
import { mkdirSync } from 'node:fs'
import { dirname } from 'node:path'
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
const { chromium } = require(process.env.WEEK4_PLAYWRIGHT || 'playwright')
const url = new URL(process.env.WEEK4_FRONTEND_URL)
assert.equal(url.hostname, '127.0.0.1', 'Browser smoke test is local only')
const browser = await chromium.launch({ headless: true, channel: process.env.WEEK4_BROWSER_CHANNEL || 'chrome' })
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } })
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  await page.goto(url.origin + '/register')
  await page.getByLabel('Họ và tên', { exact: true }).fill('Học sinh kiểm thử')
  await page.getByLabel('Email', { exact: true }).fill('week4-browser@example.com')
  await page.getByLabel('Lớp', { exact: true }).selectOption('3')
  await page.getByLabel('Mật khẩu', { exact: true }).fill('BrowserTest123!')
  await page.getByLabel('Xác nhận mật khẩu', { exact: true }).fill('BrowserTest123!')
  await page.getByRole('button', { name: 'Đăng ký', exact: true }).click()
  await page.waitForURL('**/login')
  assert.equal(await page.getByLabel('Email', { exact: true }).inputValue(), 'week4-browser@example.com')
  await page.getByLabel('Mật khẩu', { exact: true }).fill('BrowserTest123!')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await page.waitForURL('**/ai-tutor')
  await page.getByRole('button', { name: 'Phiên mới', exact: true }).click()
  const input = page.getByRole('textbox', { name: 'Tin nhắn gửi gia sư AI' })
  const text = 'Máy tính gồm những bộ phận nào?'
  await input.fill(text)
  const sid = await page.getByRole('combobox', { name: 'Phiên học', exact: true }).inputValue()
  await page.getByRole('button', { name: 'Gửi', exact: true }).click()
  const history = page.getByLabel('Lịch sử trò chuyện', { exact: true })
  await history.getByText(text, { exact: true }).waitFor()
  await history.getByText('Phản hồi thử nghiệm', { exact: true }).waitFor()
  await page.reload()
  await history.getByText(text, { exact: true }).waitFor()
  await page.getByRole('button', { name: 'Kết thúc phiên', exact: true }).click()
  await page.getByText('Phiên học đã kết thúc. Em có thể mở phiên mới.', { exact: true }).waitFor()
  assert.equal(await input.isDisabled(), true)
  await page.getByRole('button', { name: 'Phiên mới', exact: true }).click()
  await input.fill('Bản nháp')
  await page.getByRole('combobox', { name: 'Phiên học', exact: true }).selectOption(sid)
  await history.getByText(text, { exact: true }).waitFor()
  if (process.env.WEEK4_SCREENSHOT) {
    mkdirSync(dirname(process.env.WEEK4_SCREENSHOT), { recursive: true })
    await page.screenshot({ path: process.env.WEEK4_SCREENSHOT, fullPage: true })
  }
  await page.setViewportSize({ width: 390, height: 844 })
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true)
  await page.setViewportSize({ width: 1280, height: 900 })
  await page.getByRole('button', { name: /Học sinh kiểm thử/ }).click()
  await page.getByRole('button', { name: 'Đăng xuất', exact: true }).click()
  await page.waitForURL('**/login')
  assert.equal(await page.evaluate(() => sessionStorage.getItem('genai-access-token')), null)
  await page.getByLabel('Email', { exact: true }).fill('week4-browser@example.com')
  await page.getByLabel('Mật khẩu', { exact: true }).fill('BrowserTest123!')
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
  await page.waitForURL('**/ai-tutor')
  await page.getByRole('combobox', { name: 'Phiên học', exact: true }).selectOption(sid)
  await history.getByText(text, { exact: true }).waitFor()
  await page.evaluate(() => sessionStorage.setItem('genai-access-token', 'expired-invalid-test-token'))
  await page.reload()
  await page.waitForURL('**/login')
  assert.deepEqual(errors, [])
  console.log(JSON.stringify({ status: 'passed', checks: [
    'register', 'email_prefill', 'login', 'create_session', 'send_and_demo_label',
    'reload_persists', 'close_blocks_send', 'switch_history', 'mobile_no_overflow',
    'logout_clears_token', 'login_restores_history', 'invalid_token_redirect', 'no_browser_errors'
  ] }))
} finally { await browser.close() }
